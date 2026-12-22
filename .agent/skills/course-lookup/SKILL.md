---
name: course-lookup
description: 在 SEUdaily 云课堂定位课程、教学班和具体录像节次，适用于按课表、教师、日期查回放或跨班对比取样。
---

用 search-capabilities 查找工具，再用 invoke-capability 按名称调用。只查当前账号可访问的内容。

1. “我的课”先用 get-course-schedule 取课程名、教师、节次和 scheduleId。把相对日期换成当地校历对应的日期范围，留意调课和连堂。
2. 查其他班用 resolve-course 的 search 模式，传 query 和可选 semester。核对完整课名、学期和教师，保留联合署名。跨班比较先对齐章节，排除实验、答疑和空画面，不能只按同一日期配对。
3. 用 sessions 模式传 courseName、teacherName 或 source=schedule 和 scheduleId。再用 resolve 模式指定 courseDate。手工目标用 source=manual、courseName、teacherName 和当天完整的 weeklyPeriods。遇到 period_mismatch 检查实际节次，ambiguous 时先澄清候选。
4. 从 session.lessons 取每节的 courseId。它和教学班 teclId 不同。hasAiContent 只提示字幕状态，回放可用性以实际提取结果为准。

只需定位时到这里为止。报告班级、日期、节次和核实范围。需要核实讲解时可接 course-slides 或 course-audio。不得披露登录材料或带签名的媒体地址。
