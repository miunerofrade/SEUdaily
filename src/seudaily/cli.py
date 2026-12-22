from __future__ import annotations

import json
import os
import sys
import traceback
from datetime import datetime, timedelta, timezone
from typing import Any

from .campus_network import failure_result, network_category, sanitize_campus_result
from . import __version__
from .document_parser import parse_document
from .service import (
    CourseService,
    extract_slides,
    summarize_course,
    transcribe_cloud,
    transcribe_local,
)
from .schedule import ScheduleService
from .focus import FocusService
from .protocol import normalize_tool_result
from .runtime_paths import env_value, runtime_root
from .training_plan import TrainingPlanService
from .web_reader import read_web_page


def _course_service(payload: dict[str, Any]) -> CourseService:
    return CourseService(
        target_url=payload.get("targetUrl", "https://cvs.seu.edu.cn"),
        username=payload.get("username"),
        password=payload.get("password"),
        cookie_file=payload.get("cookieFile", "cookies.json"),
        export_dir=payload.get("exportDir", "exports"),
    )


def _schedule_service(payload: dict[str, Any]) -> ScheduleService:
    return ScheduleService(
        target_url=payload.get(
            "targetUrl",
            "https://ehall.seu.edu.cn/jwapp/sys/wdkb/*default/index.do",
        ),
        cookie_file=payload.get("cookieFile", ".seudaily/ehall-cookies.json"),
        cache_file=payload.get("cacheFile", ".seudaily/schedule.json"),
        customization_file=payload.get(
            "customizationFile", ".seudaily/schedule-user.json"
        ),
        username=payload.get("username"),
        password=payload.get("password"),
    )


def _notice_service(payload: dict[str, Any]):
    from .notice_adapters import create_notice_adapter

    return create_notice_adapter(payload)


def _focus_service(payload: dict[str, Any]) -> FocusService:
    return FocusService(
        state_file=payload.get("stateFile", ".seudaily/focus.json"),
        schedule_cache_file=payload.get("scheduleCacheFile", ".seudaily/schedule.json"),
        schedule_customization_file=payload.get(
            "scheduleCustomizationFile", ".seudaily/schedule-user.json"
        ),
        export_dir=payload.get("exportDir", "exports"),
    )


def _training_plan_service(payload: dict[str, Any]) -> TrainingPlanService:
    return TrainingPlanService(
        cookie_file=payload.get("cookieFile", ".seudaily/ehall-cookies.json"),
        cache_file=payload.get("cacheFile", ".seudaily/training-plan.json"),
        schedule_cache_file=payload.get("scheduleCacheFile", ".seudaily/schedule.json"),
        override_file=payload.get("overrideFile", ".seudaily/training-plan-user.json"),
    )


def _resolve_course_target(
    payload: dict[str, Any], target: dict[str, Any]
) -> dict[str, Any]:
    source = target.get("source", "manual")
    course_date = target.get("courseDate")
    if source == "schedule":
        schedule_id = target.get("scheduleId")
        if not schedule_id:
            raise ValueError("schedule 目标必须提供 scheduleId")
        course = ScheduleService(
            cache_file=payload.get("scheduleCacheFile", ".seudaily/schedule.json")
        ).resolve_course(schedule_id, semester=target.get("semester"))
        resolved = {
            "courseName": course["courseName"],
            "teacherName": course["teacherName"],
            "weeklyPeriods": course["weeklyPeriods"],
            "courseDate": course_date,
            "scheduleId": schedule_id,
        }
        resolved_semester = target.get("semester") or course.get("semester")
        if resolved_semester:
            resolved["semester"] = resolved_semester
        return resolved
    if source == "manual":
        missing = [
            name
            for name in ("courseName", "teacherName", "weeklyPeriods")
            if not target.get(name)
        ]
        if missing:
            raise ValueError(f"manual 目标缺少字段: {', '.join(missing)}")
        resolved = {
            "courseName": target["courseName"],
            "teacherName": target["teacherName"],
            "weeklyPeriods": target["weeklyPeriods"],
            "courseDate": course_date,
        }
        if target.get("semester"):
            resolved["semester"] = target["semester"]
        return resolved
    raise ValueError("target.source 必须是 schedule 或 manual")


def _dispatch(request: dict[str, Any]) -> dict[str, Any]:
    action = request.get("action")
    payload = request.get("payload") or {}

    if action == "campus-sms":
        from .campus_auth import sms_challenge_action, CampusAuthError

        try:
            return sms_challenge_action(
                payload.get("challengeId"),
                payload.get("operation"),
                str(payload.get("code", "")),
            )
        except CampusAuthError as error:
            return {"status": "failed", "message": str(error)}
    if action in {
        "vpn-status",
        "vpn-connect",
        "vpn-disconnect",
        "vpn-verify",
        "vpn-resend",
    }:
        from .vpn import manager

        vpn = manager()
        state = (
            vpn.status()
            if action == "vpn-status"
            else vpn.connect(payload.get("port"))
            if action == "vpn-connect"
            else vpn.disconnect()
            if action == "vpn-disconnect"
            else vpn.resend()
            if action == "vpn-resend"
            else vpn.verify(str(payload.get("code", "")))
        )
        return {"status": "completed", "summary": state["message"], "data": state}
    if action == "reveal-ramdisk":
        from .ramdisk import reveal_ramdisk

        return reveal_ramdisk()
    if action in {"ramdisk-status", "mount-ramdisk", "unmount-ramdisk"}:
        from .ramdisk import manage_ramdisk

        operation = {
            "ramdisk-status": "status",
            "mount-ramdisk": "mount",
            "unmount-ramdisk": "unmount",
        }[action]
        return manage_ramdisk(operation, str(payload.get("size", "1G")))
    if action == "health":
        return {
            "version": __version__,
            "tools": [
                "authorize",
                "authorize-schedule",
                "get-schedule",
                "get-current-date",
                "save-schedule-customizations",
                "apply-agent-schedule-change",
                "list-courses",
                "search-courses",
                "list-course-sessions",
                "find-course-session",
                "capture-course-audio",
                "capture-course-session",
                "capture-course-sessions",
                "transcribe-local",
                "transcribe-cloud",
                "extract-slides",
                "summarize-course",
                "read-web-page",
                "list-notices",
                "search-notices",
                "get-notice",
                "list-jwc",
                "search-jwc",
                "get-jwc-article",
                "list-cse",
                "search-cse",
                "get-cse-article",
                "get-training-plan",
                "analyze-training-plan",
                "list-focus",
                "upsert-focus",
                "delete-focus",
                "claim-focus-agent-run",
                "record-focus-agent-run",
                "run-focus-cycle",
                "run-course-focus-queue",
                "acknowledge-course-focus-alert",
            ],
        }
    if action == "authorize":
        return _course_service(payload).authorize()
    if action == "authorize-schedule":
        return _schedule_service(payload).authorize(
            timeout_seconds=payload.get("timeoutSeconds", 300),
            reset_session=payload.get("resetSession", True),
        )
    if action == "get-schedule":
        return _schedule_service(payload).get_schedule(
            refresh=payload.get("refresh", False),
            local_only=payload.get("localOnly", False),
            semester=payload.get("semester"),
            include_available_semesters=payload.get("includeAvailableSemesters", False),
            prefetch_available_semesters=payload.get(
                "prefetchAvailableSemesters", True
            ),
            target_date=payload.get("date"),
        )
    if action == "get-academic-calendar":
        return _schedule_service(payload).get_calendar(
            refresh=payload.get("refresh", False),
            local_only=payload.get("localOnly", False),
        )
    if action == "get-current-date":
        now = datetime.now(timezone(timedelta(hours=8)))
        weekday_names = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        return {
            "status": "completed",
            "date": now.date().isoformat(),
            "weekday": now.isoweekday(),
            "weekdayName": weekday_names[now.isoweekday() - 1],
            "timezone": "Asia/Shanghai",
            "timestamp": now.isoformat(),
        }
    if action == "save-schedule-customizations":
        return _schedule_service(payload).save_customizations(payload)
    if action == "apply-agent-schedule-change":
        service = _schedule_service(payload)
        transport_fields = {"targetUrl", "cookieFile", "cacheFile", "customizationFile", "username", "password"}
        return service.apply_agent_change({key: value for key, value in payload.items() if key not in transport_fields})
    if action == "list-focus":
        return _focus_service(payload).list()
    if action == "upsert-focus":
        return _focus_service(payload).upsert(payload.get("item", payload))
    if action == "delete-focus":
        return _focus_service(payload).delete(payload["focusId"])
    if action == "claim-focus-agent-run":
        return _focus_service(payload).claim_agent_run(
            payload["focusId"],
            force=bool(payload.get("force", False)),
            respect_interval=bool(payload.get("respectInterval", True)),
        )
    if action == "record-focus-agent-run":
        return _focus_service(payload).record_agent_run(
            payload["focusId"],
            status=str(payload.get("runStatus") or "completed"),
            message=str(payload.get("message") or ""),
            run_id=str(payload.get("runId") or ""),
        )
    if action == "run-focus-cycle":
        return _focus_service(payload).run_cycle(
            respect_interval=bool(payload.get("respectInterval", False))
        )
    if action == "run-course-focus-queue":
        return _focus_service(payload).run_course_queue()
    if action == "acknowledge-course-focus-alert":
        return _focus_service(payload).acknowledge_course_alert(payload["jobKey"])
    if action in {"get-training-plan", "search-training-plans"}:
        return _training_plan_service(payload).get(
            refresh=bool(payload.get("refresh", False))
        )
    if action == "save-training-plan-course-override":
        return _training_plan_service(payload).save_course_override(
            plan_id=str(payload.get("planId") or ""),
            course_id=str(payload.get("courseId") or ""),
            semester=str(payload.get("semester") or ""),
            status=str(payload.get("status") or "auto"),
        )
    if action == "analyze-training-plan":
        return _training_plan_service(payload).audit(
            refresh=bool(payload.get("refresh", False)),
            plan_id=str(payload.get("planId") or ""),
        )
    if action in {
        "list-notices",
        "search-notices",
        "list-jwc",
        "list-cse",
        "search-jwc",
        "search-cse",
    }:
        if action in {"list-cse", "search-cse"}:
            payload["site"] = "cse"
        if action in {"list-notices", "list-jwc", "list-cse"}:
            return _notice_service(payload).list_articles(
                categories=payload.get("categories"),
                paths=payload.get("paths"),
                freshness=payload.get("freshness", "latest"),
                time_scope=payload.get("timeScope", "any"),
                recent_days=payload.get("recentDays", 7),
                limit=payload.get("limit", 5),
            )
        return _notice_service(payload).search(
            payload["query"],
            categories=payload.get("categories"),
            paths=payload.get("paths"),
            freshness=payload.get("freshness", "balanced"),
            time_scope=payload.get("timeScope", "any"),
            recent_days=payload.get("recentDays", 7),
            limit=payload.get("limit", 5),
        )
    if action in {"get-notice", "get-jwc-article", "get-cse-article"}:
        if action == "get-cse-article":
            payload["site"] = "cse"
        return _notice_service(payload).get_article(
            payload["articleId"], refresh=payload.get("refresh", True)
        )
    if action == "sync-notice-pdf":
        payload["site"] = payload.get("site", "jwc")
        return _notice_service(payload).read_attachment(
            payload["articleId"],
            attachment_number=payload["attachmentNumber"],
            refresh=False,
        )
    if action == "read-web-page":
        return read_web_page(
            payload["url"],
            query=payload.get("query", ""),
            include_attachments=payload.get("includeAttachments", "auto"),
            max_attachments=payload.get("maxAttachments", 3),
            timeout_seconds=payload.get("timeoutSeconds", 20),
        )
    if action == "list-courses":
        return _course_service(payload).list_courses()
    if action == "search-courses":
        return _course_service(payload).search_courses(
            payload["query"], semester=payload.get("semester")
        )
    if action == "list-course-sessions":
        return _course_service(payload).list_course_sessions(
            course_name=payload["courseName"],
            teacher_name=payload["teacherName"],
            semester=payload.get("semester"),
        )
    if action == "find-course-session":
        target = _resolve_course_target(payload, payload.get("target", payload))
        return _course_service(payload).find_course_session(
            course_name=target["courseName"],
            teacher_name=target["teacherName"],
            weekly_periods=target["weeklyPeriods"],
            course_date=target.get("courseDate"),
            semester=target.get("semester"),
        )
    if action == "capture-course-audio":
        return _course_service(payload).capture_course_audio(
            payload["courseId"], payload["startSec"], payload["durationSec"], payload.get("output", "wav")
        )
    if action == "capture-course-session":
        target = _resolve_course_target(payload, payload.get("target", payload))
        return _course_service(payload).capture_course_session(
            course_name=target["courseName"],
            teacher_name=target["teacherName"],
            weekly_periods=target["weeklyPeriods"],
            course_date=target.get("courseDate"),
            semester=target.get("semester"),
            need_subtitle=payload.get("needSubtitle", True),
            need_ppt=payload.get("needPpt", False),
            keep_media=payload.get("keepMedia", False),
            asr_engine=payload.get("asrEngine", "local"),
            model_path=payload.get("modelPath"),
            asr_api_key=payload.get("asrApiKey"),
            asr_model=payload.get("asrModel", "paraformer-realtime-v2"),
        )
    if action == "capture-course-sessions":
        raw_targets = payload.get("targets", payload.get("sessions", []))
        sessions = [_resolve_course_target(payload, target) for target in raw_targets]
        return _course_service(payload).capture_course_sessions(
            sessions=sessions,
            max_concurrency=payload.get("maxConcurrency", 2),
            need_subtitle=payload.get("needSubtitle", True),
            need_ppt=payload.get("needPpt", False),
            keep_media=payload.get("keepMedia", False),
            asr_engine=payload.get("asrEngine", "local"),
            model_path=payload.get("modelPath"),
            asr_api_key=payload.get("asrApiKey"),
            asr_model=payload.get("asrModel", "paraformer-realtime-v2"),
        )
    if action == "list-dates":
        return _course_service(payload).list_dates()
    if action == "capture-course":
        return _course_service(payload).capture_course(
            target_date=payload.get("targetDate", "自动获取最新"),
            need_subtitle=payload.get("needSubtitle", True),
            need_ppt=payload.get("needPpt", False),
            keep_media=payload.get("keepMedia", False),
            asr_engine=payload.get("asrEngine", "local"),
            model_path=payload.get("modelPath"),
            asr_api_key=payload.get("asrApiKey"),
            asr_model=payload.get("asrModel", "paraformer-realtime-v2"),
        )
    if action == "transcribe-local":
        return transcribe_local(
            media_path=payload["mediaPath"],
            model_path=payload["modelPath"],
            output_dir=payload.get("outputDir", "exports/subtitle"),
            task_name=payload["taskName"],
        )
    if action == "transcribe-cloud":
        return transcribe_cloud(
            audio_path=payload["audioPath"],
            output_dir=payload.get("outputDir", "exports/subtitle"),
            task_name=payload["taskName"],
            api_key=payload.get("apiKey"),
            model=payload.get("model", "paraformer-realtime-v2"),
        )
    if action == "extract-slides":
        return extract_slides(
            video_path=payload["videoPath"],
            output_dir=payload.get("outputDir", "exports/media"),
            task_name=payload["taskName"],
            interval_sec=payload.get("intervalSec", 10),
        )
    if action == "summarize-course":
        return summarize_course(
            export_dir=payload.get("exportDir", "exports"),
            course_name=payload["courseName"],
            source_type=payload.get("sourceType", "batch"),
            date_teacher=payload.get("dateTeacher"),
            transcript_paths=payload.get("transcriptPaths"),
            content=payload.get("content"),
            summary_instructions=payload.get("summaryInstructions"),
            output_name=payload.get("outputName"),
            api_key=payload.get("apiKey"),
            llm_engine=payload.get("llmEngine", "DeepSeek (api.deepseek.com)"),
            base_url=payload.get("baseUrl"),
            model=payload.get("model"),
        )
    if action == "knowledge-index":
        from .knowledge_index import operate

        return operate(payload)
    if action == "parse-document":
        return parse_document(path=payload["path"], filename=payload.get("filename"))
    raise ValueError(f"未知工具动作: {action}")


def dispatch(request: dict[str, Any]) -> dict[str, Any]:
    action = str(request.get("action") or "")
    payload = request.get("payload") or {}
    try:
        result = _dispatch(request)
    except Exception as error:
        category = network_category(action, payload, error)
        if category is None:
            raise
        return failure_result(category)
    return sanitize_campus_result(action, payload, result)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    try:
        runtime_root(env_value("SEUDAILY_PROJECT_ROOT") or os.getcwd())
        if len(sys.argv) >= 3 and sys.argv[1] == "notice-worker":
            payload = json.loads(sys.argv[2])
            payload["backgroundSync"] = False
            _notice_service(payload).sync_pending()
            return
        request = json.load(sys.stdin)
        result = dispatch(request)
        result = normalize_tool_result(
            request.get("action", "unknown"),
            result,
            requested_task_id=(request.get("payload") or {}).get("taskId"),
        )
        print(json.dumps({"ok": True, "data": result}, ensure_ascii=False))
    except Exception as exc:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": str(exc),
                    "type": type(exc).__name__,
                },
                ensure_ascii=False,
            )
        )
        traceback.print_exc(file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
