from __future__ import annotations

import math
import os
import shutil
import tempfile
import time
from pathlib import Path
from contextlib import closing
from urllib.parse import urlsplit

import cv2
import img2pdf

from .cancellation import raise_if_cancelled


class PPTExtractor:
    def __init__(self, video_path: str, output_dir: str, task_name: str,
                 interval_sec: int = 10, diff_threshold: float = 2.0, *, course_id=None):
        if not math.isfinite(interval_sec) or interval_sec <= 0:
            raise ValueError("intervalSec 必须为有限正数")
        self.video_path = str(video_path)
        self.course_id = course_id
        self.output_dir = Path(output_dir)
        self.task_name = task_name
        self.interval_sec = interval_sec
        self.diff_threshold = diff_threshold
        # Allocate on extraction, with a unique name to avoid cross-task cleanup.
        self.temp_dir: Path | None = None

    def _write_timestamps(self, source, destination, timestamps):
        import pikepdf

        with pikepdf.open(source) as pdf:
            with pdf.open_outline() as outline:
                for index, (page, ms) in enumerate(zip(pdf.pages, timestamps, strict=True)):
                    raise_if_cancelled()
                    page.obj["/SEUVideoTimeMs"] = ms
                    if self.course_id is not None:
                        page.obj["/SEUCourseId"] = str(self.course_id)
                    minutes, seconds = divmod(ms // 1000, 60)
                    label = f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02}.{ms % 1000:03}"
                    outline.root.append(pikepdf.OutlineItem(label, index))
            pdf.save(destination)

    def _get_time(self):
        return time.strftime('%H:%M:%S')

    def _frames(self):
        if urlsplit(self.video_path).scheme in ("http", "https"):
            from .remote_frames import remote_frames
            yield from remote_frames(self.video_path, self.interval_sec)
            return
        cap = cv2.VideoCapture(self.video_path)
        try:
            if not cap.isOpened():
                raise RuntimeError("OpenCV 无法打开视频文件")
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            if not math.isfinite(fps) or fps <= 0 or total_frames <= 0:
                raise ValueError("无法读取有效视频元数据")
            frame_step = max(1, int(fps * self.interval_sec))
            for current in range(0, total_frames, frame_step):
                raise_if_cancelled()
                cap.set(cv2.CAP_PROP_POS_FRAMES, current)
                success, frame = cap.read()
                raise_if_cancelled()
                if not success:
                    raise RuntimeError("无法解码视频帧")
                yield round(current * 1000 / fps), frame
        finally:
            cap.release()

    def extract_and_build_pdf(self, ignore_bottom_right_ratio=0.25):
        raise_if_cancelled()
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.temp_dir = Path(tempfile.mkdtemp(prefix=".temp_ppt_", dir=self.output_dir))
        try:
            yield f"[{self._get_time()}] 每 {self.interval_sec} 秒抽帧，开始视觉去重"
            previous = None
            saved_images = []
            timestamps = []
            with closing(self._frames()) as frames:
                for ms, frame in frames:
                    raise_if_cancelled()
                    gray = cv2.GaussianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (5, 5), 0)
                    if gray.max() <= 24:
                        continue
                    ratio = 100.0
                    if previous is not None and previous.shape == gray.shape:
                        diff = cv2.absdiff(gray, previous)
                        _, threshold = cv2.threshold(diff, 15, 255, cv2.THRESH_BINARY)
                        ratio = cv2.countNonZero(threshold) / gray.size * 100
                    if previous is None or ratio > self.diff_threshold:
                        image = self.temp_dir / f"slide_{len(saved_images) + 1:04d}.jpg"
                        success, encoded = cv2.imencode('.jpg', frame)
                        if not success:
                            raise RuntimeError("PPT 切片编码失败")
                        encoded.tofile(str(image))
                        saved_images.append(str(image))
                        timestamps.append(ms)
                        previous = gray
                        yield f"[{self._get_time()}] 捕获第 {len(saved_images)} 页 (变动率: {ratio:.2f}%)"
            if not saved_images:
                raise RuntimeError("未提取到有效幻灯片")
            raise_if_cancelled()
            raw_pdf = self.temp_dir / "slides.pdf"
            with raw_pdf.open("wb") as target:
                img2pdf.convert(saved_images, outputstream=target)
            raise_if_cancelled()
            temporary_pdf = self.temp_dir / "indexed.pdf"
            self._write_timestamps(raw_pdf, temporary_pdf, timestamps)
            raise_if_cancelled()
            pdf_path = self.output_dir / f"{self.task_name}_PPT.pdf"
            os.replace(temporary_pdf, pdf_path)
            yield f"[{self._get_time()}] PDF 归档成功: {pdf_path.name}"
        finally:
            if self.temp_dir is not None:
                shutil.rmtree(self.temp_dir, ignore_errors=True)
