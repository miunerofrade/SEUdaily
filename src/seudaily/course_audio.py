"""Decode only the requested course interval into a local mono WAV."""
import os
import tempfile
import wave
from uuid import uuid4
from pathlib import Path

from .cancellation import raise_if_cancelled
from .remote_frames import open_remote

RATE = 16000


def _write_window(video, stream, start, duration, output):
    import av

    origin = stream.start_time or 0
    target = origin + int(start / stream.time_base)
    video.seek(target, stream=stream, backward=True)
    resampler = av.AudioResampler(format="s16", layout="mono", rate=RATE)
    limit = duration * RATE
    written = 0

    def emit(chunk):
        nonlocal written
        if chunk.pts is None:
            raise ValueError("音频缺少时间戳")
        offset = round((chunk.pts * chunk.time_base - target * stream.time_base) * RATE)
        left = max(0, written - offset)
        right = min(chunk.samples, limit - offset)
        if right <= left:
            return
        if offset > written:
            output.writeframesraw(bytes(2 * (offset - written)))
        output.writeframesraw(bytes(chunk.planes[0])[2 * left:2 * right])
        written = offset + right

    for frame in video.decode(stream):
        raise_if_cancelled()
        if frame.pts is not None and frame.pts >= target + duration / stream.time_base:
            break
        for chunk in resampler.resample(frame):
            emit(chunk)
        if written >= limit:
            break
    for chunk in resampler.resample(None):
        emit(chunk)
    return written


def validate_window(course_id, start, duration):
    if (any(type(i) is not int for i in (course_id, start, duration))
            or course_id <= 0 or start < 0 or not 1 <= duration <= 300):
        raise ValueError("请提供有效课次、非负起点和 1 到 300 秒的整数时长")


def clip_audio(views, folder, course_id, start, duration):
    validate_window(course_id, start, duration)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for view in sorted(views, key=lambda v: str(v.get("viewNum")) != "5"):
        url = view.get("url")
        if not url:
            continue
        with open_remote(url) as video:
            if not video.streams.audio:
                continue
            with tempfile.TemporaryDirectory(dir=folder) as scratch:
                tmp = Path(scratch) / "clip.wav"
                with wave.open(str(tmp), "wb") as out:
                    out.setparams((1, 2, RATE, 0, "NONE", ""))
                    samples = _write_window(video, video.streams.audio[0], start, duration, out)
                if not samples:
                    raise ValueError("所选区间没有音频")
                raise_if_cancelled()
                path = folder / f"{course_id}-{start}-{duration}-{uuid4().hex}.wav"
                os.replace(tmp, path)
                return path, samples / RATE
    raise ValueError("该课次没有可用音轨")
