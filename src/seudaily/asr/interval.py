"""Read a short course interval as text without sending a recording to an ASR provider."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from ..cancellation import raise_if_cancelled
from ..capture import official_segments
from ..course_audio import clip_audio
from ..optional_runtime import ensure_media_dependencies
from ..runtime_paths import env_value
from ..subprocess_utils import hidden_process_options


def _result(course_id, start, duration, source, segments):
    # Keep a readable transcript even when the tool bridge caps lists at 12 items.
    def stamp(ms):
        return f"{ms // 60000:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"

    lines = []
    for item in segments:
        lines.append(f"[{stamp(item['startMs'])}–{stamp(item['endMs'])}] {item['text']}")
    return {"status": "completed", "courseId": course_id, "source": source,
            "startSec": start, "durationSec": duration, "transcript": "\n".join(lines),
            "message": "已返回相交的官方字幕。" if source == "official" else "已返回本地语音识别结果，请核对术语和数字。"}


def _whisper(executable, model, audio):
    prefix = audio.with_suffix("")
    args = [executable, "-m", str(model), "-f", str(audio), "-l", "auto", "-oj", "-of", str(prefix)]
    with subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, **hidden_process_options()) as proc:
        deadline = time.monotonic() + 300
        try:
            while proc.poll() is None:
                raise_if_cancelled()
                if time.monotonic() >= deadline:
                    raise TimeoutError
                time.sleep(0.2)
        finally:
            if proc.poll() is None:
                proc.kill()
        if proc.returncode:
            raise RuntimeError("whisper-cli failed")
    return json.loads(prefix.with_suffix(".json").read_text(encoding="utf-8"))["transcription"]


def read_interval(client, course_id, start, duration, output):
    if output != "local":
        data = client.subtitle(course_id).get("data") or {}
        matches = [s for s in official_segments(data)
                   if s["startMs"] is not None and s["startMs"] < (start + duration) * 1000
                   and s["endMs"] > start * 1000]
        if matches:
            return _result(course_id, start, duration, "official",
                           sorted(matches, key=lambda s: s["startMs"]))
        if output == "official":
            return {"status": "failed", "message": "该时段没有可定位的官方字幕。"}

    executable = shutil.which("whisper-cli")
    model = Path(env_value("SEUDAILY_WHISPER_MODEL", "") or "").expanduser()
    if not executable or not model.is_file():
        return {"status": "failed", "message": "本地转写需要 whisper.cpp 的 whisper-cli 和 "
                "SEUDAILY_WHISPER_MODEL 指向的本地多语种模型文件。未下载或上传录音。"}
    views = client.play(course_id).get("courseVodViewList") or []
    if not views:
        return {"status": "failed", "message": "该课次暂无回放。"}
    ensure_media_dependencies()
    with tempfile.TemporaryDirectory(prefix="course-asr-") as folder:
        audio, seconds = clip_audio(views, folder, course_id, start, duration)
        rows = _whisper(executable, model.resolve(), audio)
        raise_if_cancelled()
        segments = []
        for row in rows:
            left = max(0, int(row["offsets"]["from"]))
            right = min(round(seconds * 1000), int(row["offsets"]["to"]))
            text = row["text"].strip()
            if text and right > left:
                segments.append({"startMs": start * 1000 + left, "endMs": start * 1000 + right,
                                 "text": text})
        if not segments:
            return {"status": "failed", "message": "该片段未识别到有效文字。"}
        return _result(course_id, start, seconds, "local", segments)
