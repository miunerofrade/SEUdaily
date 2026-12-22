import io
import re

import httpx
import pytest

from seudaily.remote_frames import RangeReader


def test_seek_only_requests_needed_range():
    def handle(request):
        assert request.headers["Range"] == "bytes=500000-500002"
        return httpx.Response(206, headers={"Content-Range": "bytes 500000-500002/600000"},
                              stream=httpx.ByteStream(b"abc"))

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        reader = RangeReader(client, "https://example.org/course.mp4")
        reader.seek(500000)
        assert reader.read(3) == b"abc"
        assert reader.seek(0, io.SEEK_END) == 600000
        assert reader.read(1) == b""
        assert reader.received == 3


@pytest.mark.parametrize("status,header", [(200, ""), (206, "bytes 0-2/600000")])
def test_invalid_range_is_rejected_before_reading_body(status, header):
    def forbidden():
        pytest.fail("unexpected full download")
        yield b""

    def handle(request):
        return httpx.Response(status, headers={"Content-Range": header}, content=forbidden())

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        reader = RangeReader(client, "https://example.org/course.mp4")
        reader.seek(500000)
        with pytest.raises(IOError):
            reader.read(3)


def test_remote_pdf_skips_black_and_duplicate_frames(tmp_path, monkeypatch):
    av = pytest.importorskip("av")
    pytest.importorskip("cv2")
    pytest.importorskip("img2pdf")
    import numpy as np
    import pikepdf
    from seudaily.ppt import PPTExtractor

    data = io.BytesIO()
    with av.open(data, "w", format="mp4") as container:
        stream = container.add_stream("libx264", rate=1)
        stream.codec_context.width, stream.codec_context.height = 160, 96
        for value in (0, 0, 100, 100, 100, 100, 200, 200):
            arr = np.full((96, 160, 3), value, dtype=np.uint8)
            container.mux(stream.encode(av.VideoFrame.from_ndarray(arr, format="bgr24")))
        container.mux(stream.encode())
    body = data.getvalue()

    def handle(request):
        first, last = map(int, re.fullmatch(r"bytes=(\d+)-(\d+)", request.headers["range"]).groups())
        last = min(last, len(body) - 1)
        return httpx.Response(206, headers={"Content-Range": f"bytes {first}-{last}/{len(body)}"},
                              stream=httpx.ByteStream(body[first:last + 1]))

    client = httpx.Client(transport=httpx.MockTransport(handle))
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: client)
    url = "https://example.org/course.mp4?auth_key=private"
    logs = list(PPTExtractor(url, tmp_path, "test", interval_sec=2, course_id=45).extract_and_build_pdf())
    pdf_path = tmp_path / "test_PPT.pdf"
    assert list(tmp_path.iterdir()) == [pdf_path]
    assert "private" not in str(logs)
    with pikepdf.open(pdf_path) as pdf:
        assert [p.obj.SEUVideoTimeMs for p in pdf.pages] == [2000, 6000]
        assert all(str(p.obj.SEUCourseId) == "45" for p in pdf.pages)
        with pdf.open_outline() as outline:
            assert [x.title for x in outline.root] == ["00:00:02.000", "00:00:06.000"]

    from seudaily import slide_alignment
    def recognize(paths, directory):
        assert len(paths) == 2
        return ["第一张", "第二张"]
    monkeypatch.setattr(slide_alignment, "_recognize", recognize)
    dest, timed = tmp_path / "alignment.json", tmp_path / "timed.json"
    first = slide_alignment.build_alignment(pdf_path, timed, dest, 45)
    assert first["pages"][0]["ocrText"] == "第一张"
    timed.write_text('{"courseId":45,"segments":[{"startMs":6100,"endMs":7000,"text":"补充"}]}')
    monkeypatch.setattr(slide_alignment, "_recognize", lambda *_: pytest.fail("重复 OCR"))
    second = slide_alignment.build_alignment(pdf_path, timed, dest, 45)
    assert second["pages"][1]["subtitles"][0]["text"] == "补充"
