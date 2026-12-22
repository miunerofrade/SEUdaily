import io
import re
import wave
from unittest.mock import MagicMock

import httpx
import pytest

from seudaily.course_audio import clip_audio
from seudaily.service import CourseService


@pytest.mark.parametrize("start,duration", [(-1, 5), (0, 0), (0, 301), (1.1, 2), (True, 5)])
def test_invalid_window_never_reads_media(tmp_path, start, duration):
    with pytest.raises(ValueError):
        clip_audio([], tmp_path / "unused", 42, start, duration)
    assert not list(tmp_path.iterdir())


def test_clip_failure_is_redacted_and_atomic(tmp_path, monkeypatch):
    from seudaily import course_audio

    service = CourseService(export_dir=tmp_path)
    api = MagicMock()
    monkeypatch.setattr(service, "_http", lambda: api)
    api.__enter__.return_value.play.return_value = {
        "courseVodViewList": [{"url": "https://example.org/media?secret"}]}
    container = MagicMock()
    monkeypatch.setattr(course_audio, "open_remote", lambda url: container)

    def fail(*args):
        raise IOError("secret")

    monkeypatch.setattr(course_audio, "_write_window", fail)
    result = service.capture_course_audio(42, 5, 10)
    assert result["status"] == "failed" and "secret" not in str(result)
    assert not list((tmp_path / "audio").iterdir())


def test_clip_uses_partial_requests_and_respects_boundaries(tmp_path, monkeypatch):
    av = pytest.importorskip("av")
    import numpy as np

    data = io.BytesIO()
    with av.open(data, "w", format="mp4") as container:
        audio = container.add_stream("aac", rate=48000)
        audio.codec_context.layout = "mono"
        for second in range(4):
            t = np.arange(48000) / 48000
            signal = np.sin(t * 2 * np.pi * 440) * (0.5 if second == 1 else 0)
            frame = av.AudioFrame.from_ndarray(signal[None, :].astype("float32"), format="flt", layout="mono")
            frame.sample_rate = 48000
            container.mux(audio.encode(frame))
        container.mux(audio.encode())
    body = data.getvalue()

    def handle(request):
        assert request.url.path == "/screen"
        first, last = map(int, re.fullmatch(r"bytes=(\d+)-(\d+)", request.headers["range"]).groups())
        last = min(last, len(body) - 1)
        return httpx.Response(206, headers={"Content-Range": f"bytes {first}-{last}/{len(body)}"},
                              stream=httpx.ByteStream(body[first:last + 1]))

    factory = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: factory(transport=httpx.MockTransport(handle)))
    views = [{"url": "https://example.org/other"}, {"viewNum": "5", "url": "https://example.org/screen"}]
    path, length = clip_audio(views, tmp_path, 42, 1, 1)
    assert length == 1
    with wave.open(str(path)) as wav:
        assert wav.getparams()[:4] == (1, 2, 16000, 16000)
        samples = np.frombuffer(wav.readframes(16000), dtype="<i2")
        assert np.abs(samples).mean() > 8000
    with pytest.raises(ValueError):
        clip_audio(views, tmp_path, 42, 20, 1)
    assert list(tmp_path.iterdir()) == [path]


def test_text_window_returns_only_overlaps_without_playback(tmp_path, monkeypatch):
    from seudaily.cli import dispatch

    api = MagicMock()
    monkeypatch.setattr(CourseService, "_http", lambda self: api)
    client = api.__enter__.return_value
    client.subtitle.return_value = {"data": {"afterAssemblyList": [
        {"bg": 0, "ed": 1000, "res": "before"},
        {"bg": 1900, "ed": 2100, "res": "last"},
        {"bg": 950, "ed": 1250, "res": "first"},
        {"bg": 2000, "ed": 3000, "res": "after"},
        {"res": "unknown"},
    ]}}
    request = {"action": "capture-course-audio", "payload": {
        "courseId": 42, "startSec": 1, "durationSec": 1, "output": "text",
        "exportDir": str(tmp_path)}}
    result = dispatch(request)
    assert result["source"] == "official"
    assert result["transcript"] == "[00:00.950–00:01.250] first\n[00:01.900–00:02.100] last"
    request["payload"].update(startSec=4, output="official")
    assert dispatch(request)["status"] == "failed"
    client.play.assert_not_called()
    assert not list(tmp_path.iterdir())


def test_text_missing_local_configuration_does_not_download(tmp_path, monkeypatch):
    service = CourseService(export_dir=tmp_path)
    api = MagicMock()
    monkeypatch.setattr(service, "_http", lambda: api)
    monkeypatch.setenv("SEUDAILY_WHISPER_MODEL", "")
    client = api.__enter__.return_value
    client.subtitle.return_value = {"data": None}
    result = service.capture_course_audio(42, 1, 3, "text")
    assert result["status"] == "failed" and "whisper-cli" in result["message"]
    client.play.assert_not_called()
    from seudaily.course_http import CourseAPIError
    client.subtitle.side_effect = CourseAPIError("denied", forbidden=True)
    assert service.capture_course_audio(42, 1, 3, "text")["status"] == "permission_denied"
    client.play.assert_not_called()


@pytest.mark.parametrize("output,failed", [("text", False), ("local", False), ("local", True)])
def test_local_transcript_offsets_and_cleans_up(tmp_path, monkeypatch, output, failed):
    from pathlib import Path
    from seudaily.asr import interval

    service = CourseService(export_dir=tmp_path)
    api = MagicMock()
    monkeypatch.setattr(service, "_http", lambda: api)
    client = api.__enter__.return_value
    client.subtitle.return_value = {"data": {"afterAssemblyList": []}}
    client.play.return_value = {"courseVodViewList": [{"url": "private"}]}
    model = tmp_path / "test.bin"
    model.touch()
    monkeypatch.setenv("SEUDAILY_WHISPER_MODEL", str(model))
    monkeypatch.setattr(interval.shutil, "which", lambda name: "whisper-cli")
    created = []

    def clip(views, folder, course_id, start, duration):
        path = Path(folder) / "sample.wav"
        path.touch()
        created.append(path)
        return path, 1.5

    def process(args, **kwargs):
        assert args[0] == "whisper-cli" and "-oj" in args
        dest = Path(args[args.index("-of") + 1] + ".json")
        dest.write_text('{"transcription":[{"offsets":{"from":250,"to":2000},"text":" demo "}]}')
        proc = MagicMock()
        proc.__enter__.return_value = proc
        proc.poll.return_value = proc.returncode = int(failed)
        return proc

    monkeypatch.setattr(interval, "clip_audio", clip)
    monkeypatch.setattr(interval.subprocess, "Popen", process)
    result = service.capture_course_audio(42, 70, 2, output)
    assert client.subtitle.call_count == int(output == "text")
    assert not created[0].parent.exists()
    assert "private" not in str(result)
    if failed:
        assert result["status"] == "failed"
    else:
        assert result["source"] == "local"
        assert result["transcript"] == "[01:10.250–01:11.500] demo"
