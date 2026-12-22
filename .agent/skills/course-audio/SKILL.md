---
name: course-audio
description: 在 SEUdaily 按时间截取课程录音，用于核实口头说明、补查缺失字幕或导出指定的本地 WAV 片段。
---

用 search-capabilities 和 invoke-capability 调用 resolve-course，从 session.lessons 取目标节次的 courseId。每节从零计时，不要把连堂时间相加。

1. 先从字幕、课件书签或用户提供的时间定位。毫秒除以 1000 后向下取整，适当提前，起点至少为零。没有线索时可先看开场、总结和切换话题的位置。
2. 调用 capture-course-audio，传整数 courseId、startSec 和 durationSec（1 至 300 秒）。检查状态、artifacts 和实际返回的 durationSec。无音轨、分片失败或越界时报告原因，不自动下载全片。
3. 工具只导出本地 WAV。环境具备听音能力时再核对内容，必要时往前后延伸，注意否定、估计和后续更正。仅拿到文件时不要声称已听过。未获授权不向外部服务发送录音。
4. 回答标明日期、节次和时间，说明抽查范围。多人陈述有差异时分别归属，区分原话、转述和推断。按用户要求保留成品或清理本次生成的临时片段，不批量删除目录。
