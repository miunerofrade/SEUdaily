"""Seek inside a signed course MP4 without handing its URL to FFmpeg."""
from __future__ import annotations

from contextlib import contextmanager
import io
import math
import re
from urllib.parse import urlsplit

import httpx

from .campus_endpoints import UI_URL
from .cancellation import raise_if_cancelled
from .vpn import campus_proxy


class RangeReader(io.RawIOBase):
    """Expose only validated partial responses, even when the origin ignores Range."""

    def __init__(self, client, url):
        self.client = client
        self.url = url
        self.position = 0
        self.size = None
        self.received = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_END and self.size is None:
            self._fetch(1)
        position = (0, self.position, self.size)[whence] + offset
        if position < 0:
            raise ValueError("无效的视频读取位置")
        self.position = position
        return position

    def _fetch(self, length):
        raise_if_cancelled()
        start = self.position
        headers = {"Range": f"bytes={start}-{start + length - 1}", "Accept-Encoding": "identity"}
        with self.client.stream("GET", self.url, headers=headers) as response:
            match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.headers.get("content-range", ""))
            if response.status_code != 206 or not match:
                raise IOError("服务器未返回有效的视频分片")
            first, last, size = map(int, match.groups())
            if (first != start or last != min(start + length, size) - 1
                    or last < first or self.size not in (None, size)):
                raise IOError("视频分片范围不一致")
            self.size = size
            data = bytearray()
            for chunk in response.iter_raw():
                raise_if_cancelled()
                if len(data) + len(chunk) > last - first + 1:
                    raise IOError("视频分片过长")
                data.extend(chunk)
            if len(data) != last - first + 1:
                raise IOError("视频分片不完整")
            self.received += len(data)
            return data

    def readinto(self, buffer):
        if not buffer or (self.size is not None and self.position >= self.size):
            return 0
        data = self._fetch(min(len(buffer), 128 * 1024))
        buffer[:len(data)] = data
        self.position += len(data)
        return len(data)


@contextmanager
def open_remote(url):
    import av

    host = urlsplit(url).hostname or ""
    proxy = campus_proxy() if host.endswith(".seu.edu.cn") else None
    with httpx.Client(proxy=proxy, headers={"Referer": UI_URL}, timeout=20) as client:
        reader = RangeReader(client, url)
        with io.BufferedReader(reader, 128 * 1024) as source, av.open(source, format="mp4") as video:
            yield video


def remote_frames(url, interval_sec):
    import av

    with open_remote(url) as video:
        stream = video.streams.video[0]
        base = stream.time_base
        start = stream.start_time or 0
        duration = float(stream.duration * base) if stream.duration else (video.duration or 0) / av.time_base
        if duration <= 0:
            raise ValueError("无法读取远程视频时长")
        for index in range(math.ceil(duration / interval_sec)):
            raise_if_cancelled()
            target = start + int(index * interval_sec / base)
            video.seek(target, stream=stream, backward=True)
            for frame in video.decode(stream):
                raise_if_cancelled()
                if frame.pts is not None and frame.pts >= target:
                    yield round((frame.pts - start) * base * 1000), frame.to_ndarray(format="bgr24")
                    break
            else:
                if (target - start) * base < duration - 1:
                    raise IOError("未能解码目标视频帧")
