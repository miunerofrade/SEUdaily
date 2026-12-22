"""Match official subtitle intervals to sampled slides. No ASR or cloud OCR."""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .cancellation import raise_if_cancelled
from .capture import _write_text_atomic


def align_segments(starts, segments):
    """Use half-open intervals. A crossing sentence appears once, on its best match."""
    pages = [{"page": i + 1, "startMs": start,
              "endMs": starts[i + 1] if i + 1 < len(starts) else None,
              "subtitles": []} for i, start in enumerate(starts)]
    unmatched = []
    for item in segments:
        start, end = item["startMs"], item["endMs"]
        if start is None or end is None or end <= start:
            unmatched.append(item)
            continue
        overlaps = []
        for page in pages:
            duration = min(end, page["endMs"] or end) - max(start, page["startMs"])
            if duration > 0:
                overlaps.append((duration, page))
        if not overlaps:
            unmatched.append(item)
            continue
        _, best = max(overlaps, key=lambda pair: pair[0])
        best["subtitles"].append({**item, "crossesPage": len(overlaps) > 1})
    return pages, unmatched


def _recognize(paths, directory):
    if sys.platform != "darwin" or not shutil.which("swift"):
        raise RuntimeError("本地课件 OCR 需要 macOS 和 Swift")
    script = Path(__file__).with_name("slide_ocr.swift")
    with tempfile.TemporaryFile() as inputs, tempfile.TemporaryFile() as output:
        inputs.write("".join(f"{path}\n" for path in paths).encode())
        inputs.seek(0)
        with subprocess.Popen(["swift", script.resolve()], cwd=directory, stdin=inputs,
                              stdout=output, stderr=subprocess.DEVNULL) as proc:
            deadline = time.monotonic() + 300
            try:
                while proc.poll() is None:
                    raise_if_cancelled()
                    if time.monotonic() >= deadline:
                        raise TimeoutError("课件 OCR 超时")
                    time.sleep(0.2)
            finally:
                if proc.poll() is None:
                    proc.kill()
            if proc.returncode:
                raise RuntimeError("Vision 文字识别失败")
        output.seek(0)
        return ["\n".join(json.loads(line)) for line in output]


def build_alignment(slides, transcript_json, destination, course_id):
    import pikepdf

    payload = json.loads(transcript_json.read_text(encoding="utf-8")) if transcript_json.exists() else {}
    if payload.get("courseId") is not None and str(payload["courseId"]) != str(course_id):
        raise ValueError("字幕课次不一致")
    cached = []
    if destination.exists() and destination.stat().st_mtime_ns >= slides.stat().st_mtime_ns:
        try:
            old = json.loads(destination.read_text(encoding="utf-8"))
            if old["courseId"] == course_id:
                cached = [(p["startMs"], p["ocrText"]) for p in old["pages"]]
        except (ValueError, KeyError, TypeError):
            pass
    starts = []
    with tempfile.TemporaryDirectory() as directory, pikepdf.open(slides) as pdf:
        for page in pdf.pages:
            raise_if_cancelled()
            if "/SEUVideoTimeMs" not in page.obj:
                raise ValueError("课件缺少页面时间")
            if str(page.obj.get("/SEUCourseId", course_id)) != str(course_id):
                raise ValueError("课件课次不一致")
            starts.append(int(page.obj.SEUVideoTimeMs))
        if not starts or any(a >= b for a, b in zip(starts, starts[1:])):
            raise ValueError("课件时间顺序无效")
        pages, unmatched = align_segments(starts, payload.get("segments", []))
        if [t for t, _ in cached] == starts:
            texts = [text for _, text in cached]
        else:
            paths = []
            for index, page in enumerate(pdf.pages):
                raise_if_cancelled()
                image = pikepdf.PdfImage(next(iter(page.images.values())))
                paths.append(image.extract_to(fileprefix=str(Path(directory) / str(index))))
            texts = _recognize(paths, directory)
        for page, text in zip(pages, texts, strict=True):
            page["ocrText"] = text
    result = {"courseId": course_id, "pages": pages, "unmatched": unmatched}
    raise_if_cancelled()
    _write_text_atomic(destination, json.dumps(result, ensure_ascii=False, indent=2))
    return result
