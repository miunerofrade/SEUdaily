import json

from seudaily.capture import process_official_json
from seudaily.slide_alignment import align_segments


def test_official_timestamps_preserve_plain_transcript_and_invalid_rows(tmp_path):
    payload = {"data": {"afterAssemblyList": [
        {"bg": "0", "ed": "8000", "res": "第一段"},
        {"bg": 8000, "ed": 14000, "res": "跨页"},
        {"bg": 14000, "ed": 13000, "res": "缺时间"},
    ]}}
    process_official_json(payload, tmp_path, "lesson", course_id=42)
    timed = json.loads((tmp_path / "lesson_transcript.json").read_text())
    assert timed["courseId"] == 42
    assert (tmp_path / "lesson_transcript.txt").read_text() == "第一段\n\n跨页\n\n缺时间"
    pages, missing = align_segments([0, 10000], timed["segments"])
    assert pages[0]["subtitles"][0]["startMs"] == 0
    assert pages[1]["subtitles"] == [
        {"startMs": 8000, "endMs": 14000, "text": "跨页", "crossesPage": True}]
    assert [s["text"] for s in missing] == ["缺时间"]


def test_no_duplication_at_boundaries():
    segments = [{"startMs": i, "endMs": i + 10, "text": str(i)} for i in (0, 10, 20)]
    pages, missing = align_segments([10, 20], segments)
    assert missing == segments[:1]
    assert [p["subtitles"][0]["text"] for p in pages] == ["10", "20"]
    assert not any(p["subtitles"][0]["crossesPage"] for p in pages)
