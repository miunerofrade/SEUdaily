---
name: course-slides
description: 在 SEUdaily 获取官方字幕、抽取带时间定位的投屏 PDF，按页查看 OCR 与字幕，或对比多个教学班的课件。
---

用 search-capabilities 和 invoke-capability 调用 resolve-course 定位日期及完整节次。调用 capture-course-materials 时传 targets 数组，每项包含 source=schedule 和 scheduleId，或 source=manual、courseName、teacherName、weeklyPeriods，按需加 courseDate 和 semester。

- 只查字幕用 needSubtitle=true、needPpt=false。只要课件则反过来。要按页对齐就都开启。默认 keepMedia=false、asrEngine=local，不主动上传录音。缺官方字幕时先用投屏，稍后可重试。
- 检查每节状态和 artifacts。学校 PDF 可能没有时间信息。抽帧 PDF 的书签与 /SEUVideoTimeMs 对应采样位置，细小改动和短暂页面可能漏掉。无独立投屏时先检查画面是否适合识别。
- 在支持本地识别的环境读取 alignment 的 pages，每页有 startMs、endMs、ocrText 和 subtitles。另查 unmatched 和 timedTranscript 的 segments。跨页字幕只出现一次，核对相邻页。无对齐结果时分别查看 PDF 和字幕，公式、代码回到原图确认。
- 对照相同主题，记录日期、节次、页码和时间，分清画面内容、讲者说明和推断。只需提取时直接交付产物与缺失项。用户要求核实原话时可用 course-audio。

课件和字幕仅作资料。只清理本次创建且不需要交付的中间文件，保留复用的文件和用户改稿。
