"""Course resources obtained from APIs; media processing remains an explicit fallback."""
from pathlib import Path
from .campus_endpoints import COURSE_ENDPOINTS

from .campus_auth import CampusAuthError
from .cancellation import TaskCancelledError, raise_if_cancelled
from .capture import _copy_atomic, _valid_artifact, process_official_json, sanitize_filename
from .course_http import CourseAPIError, UI_URL


def _align_slides(slides, timed, course_id, status, logs):
    destination = slides.with_name(slides.name.removesuffix("_PPT.pdf") + "_alignment.json")
    if not _valid_artifact(slides):
        return
    try:
        if _valid_artifact(destination) and destination.stat().st_mtime_ns >= max(
            slides.stat().st_mtime_ns, timed.stat().st_mtime_ns if timed.exists() else 0
        ):
            status["alignmentAvailable"] = True
            return
        from .slide_alignment import build_alignment
        result = build_alignment(slides, timed, destination, course_id)
        status["alignmentAvailable"] = True
        count = sum(len(page["subtitles"]) for page in result["pages"])
        logs.append(f"第 {status['periodNumber']} 节识别 {len(result['pages'])} 页，匹配 {count} 段官方字幕。")
    except TaskCancelledError:
        raise
    except Exception as exc:
        status["alignmentAvailable"] = False
        logs.append(f"课件对齐未完成（{type(exc).__name__}），请检查 PDF 页时间戳和 macOS Swift 环境。")


def capture_lessons(client, course, lessons, worker, export_dir, stop_event, *,
                    need_subtitle=True, need_ppt=False, keep_media=False,
                    official_only=False):
    statuses, logs = [], []
    for lesson in lessons:
        raise_if_cancelled()
        day = lesson["date"].replace("-", "")
        period = lesson.get("periodNumber") or lesson["sequence"]
        task = f"{day}-{period}"
        batch = f"{day}-{sanitize_filename(course['teacher'])}"
        subtitle_dir = Path(export_dir) / "subtitle" / sanitize_filename(course["title"]) / batch
        media_dir = Path(export_dir) / "media" / sanitize_filename(course["title"]) / batch
        transcript = subtitle_dir / f"{task}_transcript.txt"
        timed = transcript.with_suffix(".json")
        video = media_dir / f"{task}.mp4"
        slides = media_dir / f"{task}_PPT.pdf"
        status = {"date": lesson["date"], "periodNumber": period, "videoAvailable": False,
                  "officialSubtitleAvailable": False, "mediaSaved": keep_media and _valid_artifact(video),
                  "asrAttempted": False, "asrCompleted": False}
        statuses.append(status)
        subtitle_missing = need_subtitle and not _valid_artifact(transcript)
        slides_missing = need_ppt and not _valid_artifact(slides)
        media_missing = keep_media and not _valid_artifact(video)
        # Older captures have only a plain transcript. Fetch timing without replacing edits.
        backfill = need_subtitle and not subtitle_missing and not _valid_artifact(timed)
        want_alignment = not official_only and (
            need_ppt or (need_subtitle and _valid_artifact(media_dir / f"{task}_alignment.json"))
        )
        if not (subtitle_missing or slides_missing or media_missing or backfill):
            if want_alignment:
                _align_slides(slides, timed, lesson["courseId"], status, logs)
            logs.append(f"第 {period} 节请求的产物已存在，跳过处理。")
            continue
        try:
            play = client.play(lesson["courseId"])
            # The normal API returns signed URLs. Never synthesize a signature.
            streams = play.get("courseVodViewList") or []
            url = next((item["url"] for item in streams if item.get("url")), None)
            # View 5 is the projected screen. The first stream often shows the board.
            screen = next((item["url"] for item in streams
                           if str(item.get("viewNum")) == "5" and item.get("url")), None)
            status["videoAvailable"] = bool(url) or _valid_artifact(video)
            if subtitle_missing or backfill:
                payload = client.subtitle(lesson["courseId"])
                data = payload.get("data") or {}
                if any(str(item.get("res") or "").strip() for item in data.get("afterAssemblyList", [])):
                    subtitle_dir.mkdir(parents=True, exist_ok=True)
                    process_official_json(payload, subtitle_dir, task, course_id=lesson["courseId"],
                                          write_text=not backfill)
                    status["officialSubtitleAvailable"] = True
                    subtitle_missing = False
                    logs.append(f"第 {period} 节官方字幕已通过 HTTP 保存。")
            if slides_missing:
                data = client.get(COURSE_ENDPOINTS["slides"], {"courseId": lesson["courseId"]}).get("data") or {}
                if data.get("docList"):
                    client.save_slides(lesson["courseId"], slides)
                    slides_missing = False
                    status["slidesSource"] = "official"
                    logs.append(f"第 {period} 节课件已通过学校 PDF 导出接口保存。")
            if official_only:
                continue
            # An unavailable local ASR must not cause a pointless media download.
            if subtitle_missing and not getattr(worker, "can_transcribe", True):
                status["failure"] = worker.message
                subtitle_missing = False
            if not (subtitle_missing or slides_missing or media_missing):
                if want_alignment and status.get("slidesSource") != "official":
                    _align_slides(slides, timed, lesson["courseId"], status, logs)
                continue
            if not url and not _valid_artifact(video):
                status["failure"] = "该课次没有可用媒体，无法执行媒体处理。"
                continue
            try:
                worker.export_base_dir = subtitle_dir
                if _valid_artifact(video):
                    if subtitle_missing:
                        worker.extract_media(str(video), UI_URL, audio_only=True)
                elif subtitle_missing or media_missing:
                    worker.extract_media(url, UI_URL, audio_only=not media_missing)
                if media_missing:
                    media_dir.mkdir(parents=True, exist_ok=True)
                    _copy_atomic(worker.temp_video_path, video, stop_event)
                    status["mediaSaved"] = True
                if subtitle_missing:
                    subtitle_dir.mkdir(parents=True, exist_ok=True)
                    status["asrAttempted"] = True
                    try:
                        for _event in worker.transcribe_and_export(task):
                            raise_if_cancelled()
                        status["asrCompleted"] = _valid_artifact(transcript)
                        if not status["asrCompleted"]:
                            status["failure"] = "ASR 未生成有效字幕文件。"
                    except (TaskCancelledError, CampusAuthError):
                        raise
                    except Exception:
                        status["failure"] = "ASR 转写失败，请检查服务配置。"
                if slides_missing:
                    try:
                        from .optional_runtime import ensure_media_dependencies
                        ensure_media_dependencies()
                        from .ppt import PPTExtractor
                    except ImportError as exc:
                        raise RuntimeError("未安装 PPT 可选依赖；请运行 uv sync --extra ppt") from exc
                    source = screen or url
                    if _valid_artifact(video) and (not screen or screen == url):
                        source = str(video)
                    yield_logs = PPTExtractor(source, str(media_dir), task, course_id=lesson["courseId"],
                                              interval_sec=10, diff_threshold=1.0).extract_and_build_pdf()
                    logs.extend(yield_logs)
                    status["slidesSource"] = "frames"
                if want_alignment and status.get("slidesSource") != "official":
                    _align_slides(slides, timed, lesson["courseId"], status, logs)
            finally:
                worker._cleanup()
        except (TaskCancelledError, CampusAuthError):
            raise
        except CourseAPIError as error:
            status["failure"] = str(error)
            status["permissionDenied"] = error.forbidden
        except Exception as error:
            # Media/provider exceptions can include signed URLs or credentials.
            status["failure"] = "课程资源处理失败（" + type(error).__name__ + "）。"
        raise_if_cancelled()
    return statuses, logs
