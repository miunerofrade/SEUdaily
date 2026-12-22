<div align="center">
  <img src="https://raw.githubusercontent.com/miunerofrade/SEUdaily/main/docs/assets/logo.png" width="140" height="140" alt="SEUdaily logo" />
  <h1>SEUdaily</h1>
  <p><strong>从终端到网页，把校园日常接起来。</strong></p>
  <p>课表 · 课程资料 · 培养方案 · 校园通知 · Focus · VPN</p>

  <p>
    <a href="https://www.npmjs.com/package/seudaily"><img src="https://img.shields.io/npm/v/seudaily?style=flat-square&amp;color=155bc4&amp;label=npm" alt="npm version" /></a>
    <a href="https://github.com/miunerofrade/SEUdaily/actions/workflows/distribution-ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/miunerofrade/SEUdaily/distribution-ci.yml?branch=main&amp;style=flat-square&amp;label=CI" alt="Distribution CI" /></a>
    <a href="https://github.com/miunerofrade/SEUdaily/blob/main/LICENSE"><img src="https://img.shields.io/github/license/miunerofrade/SEUdaily?style=flat-square&amp;color=0b918a" alt="MIT license" /></a>
    <a href="#分发与运行环境"><img src="https://img.shields.io/badge/Node.js-22%20%2F%2024-155bc4?style=flat-square&amp;logo=nodedotjs&amp;logoColor=white" alt="Node.js 22 / 24" /></a>
    <a href="#分发与运行环境"><img src="https://img.shields.io/badge/Python-3.11%2B-0b918a?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.11+" /></a>
    <a href="#分发与运行环境"><img src="https://img.shields.io/badge/macOS%20%7C%20Windows%20%7C%20Linux-334155?style=flat-square" alt="macOS, Windows and Linux" /></a>
  </p>

  <p>
    <a href="#快速安装">快速安装</a> ·
    <a href="#首次配置">首次配置</a> ·
    <a href="#可以做什么">功能概览</a> ·
    <a href="#常用命令">使用说明</a> ·
    <a href="https://github.com/miunerofrade/SEUdaily/issues">反馈问题</a>
  </p>
</div>

---

面向东南大学学习与校园事务的本地助手。**安装一个包，就能使用终端聊天与共享后端。** 需要网页时启动 Web 工作台，两种界面共用会话、设置与校园工具。

普通聊天直接运行；Web、Python 和浏览器组件在首次需要时自动准备。

聊天中上传的文档自动加入[知识库](docs/knowledge.md)，后续正常提问即可跨会话检索。文本向量使用阿里云百炼 `qwen3.7-text-embedding`，聊天模型单独配置。 安装包内置[大学生手册与体育指导手册](docs/references/README.md)，启动后自动登记，在资料库“参考资料”可预览；配置向量密钥后后台自动索引。

## 快速安装

需要 **Node.js 22.22+（22.x）或 24.12+**，以及 npm。可以从 [Node.js 官网](https://nodejs.org/) 安装符合要求的版本。

```bash
npm install -g seudaily
seudaily
```

打开网页界面：

```bash
seudaily web
```

首次运行 Web 时自动安装网页组件，并打开 `http://127.0.0.1:4111`。终端和 Web 可以同时运行，共享自动启动的后端。

需要后端在所有界面退出后继续运行时，先执行 `seudaily serve`，之后照常使用 `seudaily` / `seudaily web` 连接它。部署、存储路径与验证码操作见[个人常驻服务说明](docs/service.md)。

`-g` 将命令安装到当前 Node 环境的全局目录，随后可在任意工作目录执行 `seudaily`。

校园、文档及浏览器工具在首次使用时联网准备对应组件和运行环境，后续复用缓存。普通聊天直接使用主包。

## 首次配置

运行 `seudaily settings` 打开终端设置，或在聊天输入框输入 `/settings`。使用 Tab / ↑↓ 切换字段，Ctrl+U 清空当前输入，Ctrl+S 保存，Esc 返回聊天。密码和密钥隐藏显示，留空保留原值。保存环境配置后，退出界面并执行 `seudaily stop`，再启动即可生效。

也可在 Web 的设置页面填写配置，或在用户数据目录中创建 `.env`。已有后端运行时，修改环境变量或手动编辑 `.env` 后，请先执行 `seudaily stop`，再启动。

```dotenv
DEEPSEEK_API_KEY=你的模型服务密钥
DEEPSEEK_MODEL=deepseek-flash

# 使用校园服务时填写
SEUDAILY_USERNAME=你的校园账号
SEUDAILY_PASSWORD=你的校园密码

# 使用对应功能时填写
TAVILY_API_KEY=你的搜索服务密钥
SEUDAILY_ASR_API_KEY=你的云端转写服务密钥
```

按需填写对应服务的密钥。完整配置项见 [.env.example](https://github.com/miunerofrade/SEUdaily/blob/main/.env.example)。也可以直接通过系统环境变量配置，例如：

```bash
# macOS / Linux；只影响当前终端及其子进程
export DEEPSEEK_API_KEY="你的密钥"
seudaily
```

```powershell
# Windows PowerShell
$env:DEEPSEEK_API_KEY = "你的密钥"
seudaily
```

校园服务使用校园账号，通过校园网络或本地 VPN 访问；短信与二次验证按界面提示完成。

## 可以做什么

| | 功能 | 日常用法 |
| :---: | --- | --- |
| 💬 | **对话与资料** | 终端与 Web 聊天、历史会话、Markdown 与公式、图片和文档附件 |
| 📅 | **个人课表** | 同步课程安排，调整学期日期和课程信息 |
| 📚 | **课程学习** | 查询点播与录播，获取字幕、课件与媒体，生成课程笔记 |
| 🎓 | **培养方案** | 同步个人方案，结合历年课表核对课程与学分 |
| 🔔 | **通知与 Focus** | 查看校园通知，创建、编辑和暂停关注任务 |
| 🔗 | **校园 VPN** | 建立本地代理，供校园工具及宿主机程序访问授权资源 |

聊天查课表会自动同步缺失缓存，已有缓存仅在明确要求刷新时重新同步，断网保留旧数据；同步时顺带缓存学校校历和调课通知，已有校历附件不重复下载。校历通过已有网页读取能力访问固定入口，不增加专用工具；聊天可按现有权限设置学期、增课及调整单次课程。课表、培养方案和常规课程查询优先使用 HTTP。通用网页操作与部分交互登录按需启动浏览器。

源码维护者可在 `src/seudaily/notice_categories.json` 维护教务处（`jwc`）和计软智学院（`cse`）的公开栏目。每个机构包含 `name`（中文机构名）、`host`（站点域名）和 `categories`；栏目项为 `"栏目键": ["栏目中文名", "/栏目/list.htm"]`。只支持已知站点的 WebPlus 栏目路径；修改后重新启动后端生效。现有解析、缓存、附件和 Focus 继续复用；新增栏目键如需出现在固定界面筛选或工具枚举中，也需同步对应选项。额外链接来源（例如 `news`）可只填写 `name` 和 `host`，用于资料库中文来源名，不启用新的抓取器。此配置不支持任意站点抓取、认证接口或抽取脚本。

**同一份数据，两种使用方式：** 在终端里快速提问，在网页里查看课表、培养方案、通知和资料；也可以同时使用。

交互终端会把回答中的 `$…$`、`$$…$$`、`\(…\)` 和 `\[…\]` 公式显示为 Unicode 文本排版，支持常见符号、上下标、独立分数和矩阵；字母下标使用 `F_n`、`F_(n - 1)` 等兼容写法，避免终端字体缺少 Unicode 下标字形。代码块与行内代码保持原样；未闭合、不支持或当前宽度无法容纳的公式保留 LaTeX 原文。原始会话和非交互流式/JSON 输出不受影响。

Web 输入框下方提供会话统计、累计用量和上下文占用，点击查看明细。模型与工具耗时由后端记录，模型计时不含工具执行和审批等待；TTFT 以首个思考、正文或工具参数输出为准，TPS 使用有完整计时的输出 token 加权计算，包含思考输出。上下文占用取最后一次请求的输入 token 与应用配置预算的比例，不使用累计输入量。统计随会话保存，缺少计时的旧记录不补算；模型显示名称如 `DeepSeek-Flash` 与请求中的 API 模型 ID 分开处理。

## 常用命令

```bash
seudaily                       # 默认终端聊天
seudaily chat                  # 同上；也可用 -c / --chat
seudaily web                   # 网页；也可用 -w / --web
seudaily settings              # 终端配置界面
seudaily ask "查看今天的课程"    # 单次提问
seudaily ask --stdin --json     # 从标准输入读取问题，输出 JSONL
seudaily --resume               # 选择并恢复已有会话
seudaily sessions               # 会话列表
seudaily skills                 # Skill 列表
seudaily status                 # 查看本地后端状态
seudaily stop                   # 停止本地后端
seudaily update                 # 检查并更新版本
seudaily --help                 # 完整参数说明
seudaily --version
```

自定义数据目录或后端端口：

```bash
seudaily --data-dir ./my-seudaily
seudaily web --data-dir ./my-seudaily --port 4112
```

使用相同数据目录、后端端口和应用版本的界面共享后端。

关闭 Web 启动终端时按 `Ctrl+C`；仅关闭网页标签不会结束启动器。终端聊天短按 `Ctrl+C` 取消当前运行，`Ctrl+D` 或持续重复 `Ctrl+C` 退出。自动启动的后端会在最后一个界面退出后停止。

Shell 补全：

```bash
seudaily completion zsh
# 同样支持 bash、fish、powershell；按对应 Shell 的方式加载输出
```

## 终端聊天交互

- 运行中按 Enter 将消息加入队列；支持扩展键盘协议的终端可按 Ctrl+Enter 补充到当前任务。通用入口是 `/steer 补充要求`，仅接受文字；没有运行时按下一轮排队。附件和 Skill 用普通队列。
- 工具调用按组显示，完整返回默认收起。点击组标题或 `/tools` 切换；`/tools open`、`/tools close` 展开或收起父组，`/tools 1` 切换最近一轮第一个工具的反馈。收起父组会关闭全部子反馈。Ctrl+T 继续只控制思考内容。
- 运行时显示 `◷` 耗时；每轮完成后用淡青色显示耗时、输入/输出 token 和缓存命中。底栏紧凑显示模型、思考强度、轮次/步数、输出速度及上下文占用；`/stats` 查看会话计时、TTFT、累计及各轮用量。复用 Web 的统计计算与已保存数据，缺失值显示 `—`，不猜测。
- `/effort` 打开强度选择，或 `/effort none|low|high|max` 直接设置。与 Web 共用设置，当前任务结束后可切换。
- `/messages` 查看当前分支用户消息序号；`/edit [序号] [内容]` 编辑并重新回答，不填内容打开表单；`/retry [序号]` 重新回答。默认操作最近一条用户消息，旧消息保留在原分支，原消息的附件继续携带。
- `/branch [用户消息序号]` 创建并进入分支，省略序号时从当前末尾创建；`/versions` 列出消息 ID，`/version 消息ID` 切换分支。
- `/resume` 进入正在运行的会话后自动恢复进度，等待原任务完成，不重新执行；Ctrl+C 仍可停止。CLI 不保存未发送草稿，不增加资料库浏览或文件预览。

## 附件与斜杠命令

终端中粘贴或拖入本地文件路径，文件会显示为附件项；输入提示词后按 Enter 发送。左右方向键跨过附件项，Backspace/Delete 删除对应项。图片通过本地文件路径添加。

Web 可使用附件入口上传，或将文件拖入聊天区域；输入框也支持粘贴图片和浏览器提供的剪贴板文件。仅复制文件路径不会上传文件。文字草稿、已上传附件和已选技能按会话保存在当前浏览器中，刷新或切换对话后恢复；发送后清空该会话草稿，删除会话时同步删除草稿。尚未完成的上传不能在刷新后继续。两端每条消息合计最多 **10 个附件**：

| 类型 | 格式 | 单个大小上限 |
| --- | --- | --- |
| 图片 | PNG、JPEG、WebP、GIF | 10 MB |
| 文档 | PDF、DOCX、XLSX、PPTX | 50 MB |

图片由支持图像输入的模型读取，文档解析结果随用户消息发送。

常用输入框命令：

```text
/notices
/mode
/ramdisk 768M
/ramdisk status
/ramdisk unmount
/ramdisk reveal
/vpn
/vpn connect 11081
/vpn status
/vpn verify
/vpn disconnect
```

内存盘容量支持 **64 MB–64 GB**，用于媒体临时文件；有处理任务时不能卸载。Windows 首次启用时自动下载 ImDisk Toolkit（约 750 KB）并请求管理员授权，安装完成后再次启用；已有驱动直接复用。macOS/Linux 使用系统挂载工具。Skill 选择仅作用于下一次发送，发出后清除。

`/vpn` 直接连接，复用已保存的代理端口，未设置时使用 `11081`；只有更改端口时才需要 `/vpn connect 端口`。

运行中继续输入消息并按 Enter，会进入当前会话的待发送队列。TUI 在输入框为空时按 ↑ 取回最后一条排队消息，取回即从队列移除；Web 可直接编辑或删除。取消或发送失败会暂停队列，TUI 使用 `/queue resume`，Web 点击“继续队列”。

Web 在运行中输入文字或添加附件后，发送按钮显示箭头，点击或按 Enter 加入队列；草稿为空时显示停止按钮。文字补充可按 Ctrl+Enter（也支持 Command+Enter），在当前模型响应及这一批工具调用结束后进入同一个 Agent loop，不取消正在执行的操作。附件及技能继续使用普通队列。如果本轮恰好已结束，尚未消费的补充按下一轮排队保留；取消后未处理的消息会暂停，可编辑、删除或继续。

Web 刷新、关闭页面或切换到新对话只断开显示连接，后端继续执行并保存中间内容；重新打开会话会恢复查看进度。只有点击停止才取消当前任务。后端退出或重启会结束正在执行的任务。

Web 输入框发送按钮左侧可切换思考强度（关闭、低、高、最高），保存到共享后端后对后续请求生效，重启保留；回答执行中暂不可切换。

Web 显示整轮“已思考”时长和各个工具的耗时：整轮从第一条模型响应开始计时，包含后续模型等待、工具执行和最终回答输出，等待审批时暂停；工具从实际执行到返回计时。耗时保存在历史记录中，刷新不会重新计时。左侧导航栏可拖动右边界调整宽度（220–480 px，并为内容区保留空间），双击恢复默认宽度；聚焦分隔线后也可用左右方向键调整。宽度保存在当前浏览器中，手机端继续使用抽屉导航。

`/vpn` 持续回报连接状态；已经连接时显示“VPN 已连接”。`/vpn status` 查看状态，`/vpn disconnect` 断开连接。

## 校园 VPN 与登录

只运行 VPN、不启动聊天或 Web：

```bash
seudaily vpn 11081
# 等价：seudaily --vpn 11081
```

读取环境变量或数据目录 `.env` 中的校园账号密码，缺失时直接报错。连接期间保持终端运行；短信验证码按提示输入，其他交互验证按登录提示完成。`Ctrl+C` 断开。

也可以在 Web 的 VPN 面板连接、填写验证码，并在断开后修改端口。默认 HTTP 代理为 `http://127.0.0.1:11081`，支持 HTTPS CONNECT，仅监听本机。其他程序可显式使用：

```bash
curl --noproxy '' -I -x http://127.0.0.1:11081 https://cvs.seu.edu.cn/
```

宿主机程序通过 HTTP 代理访问校园网。校园域名使用隧道中的校园 DNS，默认 `202.119.24.12`，可用 `SEUDAILY_VPN_DNS_SERVER` 修改。

VPN 与业务门户分别维护登录会话，失效时重新认证。普通登录使用 HTTP，短信验证支持应用内续接，复杂交互通过浏览器完成。

首次连接按需下载固定版本的 zju-connect 核心并校验 SHA256，也可用 `SEUDAILY_VPN_BINARY` 指定已有核心。它是独立的 AGPL-3.0 第三方程序，不包含在 npm 发布包内；对应许可证与源码入口见 [VPN 许可证说明](https://github.com/miunerofrade/SEUdaily/blob/main/docs/licensing-vpn.md)。

模型的原生工具列表只保留日期、结果读取、Skill 查询/读取、能力搜索/调用这六个入口。业务、浏览器及 Extra 工作区工具保留在服务端目录，按需通过 `search-capabilities` 查询；只有匹配项的说明和参数进入末尾工具结果，再由 `invoke-capability` 按 `name` 调用。已知名称可跨轮复用，无限时票据，每次调用仍校验参数与当前权限。普通/完全访问模式不返回工作区能力；Extra 可以发现并调用，Focus 不获得工作区权限。

Skill 全文通过 `read-skill` 按需读取，作为工具结果保留在历史加载位置；用户明确选定的 Skill 则在本轮输入后追加一次。领域关键词不再自动把 Skill 正文拼回开头的系统提示，也不再改变原生工具列表。

## Focus 与工具权限

创建 Focus 前会提示授权：该任务可免逐次工具审批，但不获得 extra 工作区文件和终端能力。编辑要求沿用同一任务与会话，后续执行使用新要求并保留历史版本；暂停停止自动执行，删除撤回授权。Focus 没有自动到期时间，登录续接请求有效期为 30 分钟。

TUI 输入 `/mode` 打开权限选择，用左右方向键选择并保存，与 Web 共享设置，下一轮生效：

| 模式 | 工具访问 |
| --- | --- |
| 普通 | 需要写入、命令和浏览器交互时逐项审批；微信支持文本确认／取消 |
| 完全访问 | 业务工具和浏览器交互免审批 |
| 完全访问-extra | 在完全访问基础上增加工作区文件与终端能力 |

模型、搜索与转写使用配置的服务。

## 数据、更新与卸载

默认数据目录：

| 系统 | 目录 |
| --- | --- |
| macOS | `~/Library/Application Support/SEUdaily` |
| Windows | `%LOCALAPPDATA%\SEUdaily` |
| Linux | `$XDG_DATA_HOME/seudaily`，未设置时为 `~/.local/share/seudaily` |

数据目录保存 `.env`、会话数据库、校园会话和设置，课程产物位于 `exports/`。后端日志位于数据目录下的 `.seudaily/logs/core.log`。可用 `--data-dir` 或 `SEUDAILY_DATA_DIR` 覆盖数据目录，用 `SEUDAILY_CACHE_DIR` 覆盖组件缓存目录。

校园 HTTP 密码登录首次使用时，在实际数据目录的 `.seudaily/campus-device.json` 原子保存随机设备标识；后续课程、课表、培养方案和 VPN 登录共享它，重启后保持稳定，短信续接也沿用同一标识。旧 Cookie 格式保持兼容。该文件不含账号密码；文件损坏时会提示检查并停止密码提交，不自动更换设备身份。如确需重置，停止后端后删除此文件，下次密码登录会生成新标识。是否影响验证码触发需要本人实测，当前没有线上验证结论。

检查并升级到最新版本：

```bash
seudaily update
```

更新命令复用当前安装位置，自动停止旧后端，完成后重新启动 `seudaily` 即可。TUI 在后台检查新版本并显示提醒，结果缓存一天，退出时取消检查。

从 1.1.2 及更早版本升级时，先运行一次：

```bash
seudaily stop
npm install -g seudaily@latest
```

组件与主包版本保持一致，首次使用时自动安装。更新或卸载后保留用户数据。

```bash
npm uninstall -g seudaily
```

迁移旧源码目录的数据：

```bash
seudaily import-data /path/to/old/SEUdaily
```

该命令复制数据并保留原件；目标数据目录须为空，源后端须先停止。

## 分发与运行环境

`seudaily` 负责安装与管理以下组件：

| npm 包 | 职责 |
| --- | --- |
| `seudaily` | 公共名称；内置 CLI、共享后端、Agent 与会话存储 |
| `@miunerofrade/seudaily-web` | 按需安装的 Web 静态页面 |
| `@miunerofrade/seudaily-python` | 校园、VPN 和可选工具的 Python 代码，以及各功能独立的依赖清单 |
| `@miunerofrade/seudaily-browser` | 按需安装的浏览器自动化服务与驱动 |

工具首次使用时优先复用已有 uv 0.11.1+ 和 Python 3.11+，缺少时自动下载。依赖安装在应用专用虚拟环境。Python 3.11、3.12、3.13 均有 CI 验证。

校园 HTTP 查询和 VPN 只安装基础 HTTP、认证及时区依赖。首次解析 PDF/Office 文档时安装文档库；首次使用课程摘要、云端转写或视频幻灯片提取时分别安装对应依赖。图片附件直接发送给模型，不触发文档或浏览器安装。

准备过程中，终端和 Web 会显示当前下载、安装阶段，以及完成或失败结果；已准备的依赖直接复用。Web 界面组件安装发生在网页打开前，进度显示在启动终端中。

通用浏览器工具按需安装浏览器服务；校园业务只有实际进入浏览器登录或页面兜底时才安装 Python Playwright。两端版本一致，共享浏览器引擎缓存。Windows 默认使用已有 Edge，macOS 使用 Playwright WebKit，Linux 使用 Playwright Firefox。Linux 浏览器所需系统库按安装提示准备；媒体处理使用系统 FFmpeg。

### 云课堂工具和 Skills

在 SEUdaily 的 Skill 菜单里按任务选择。三个技能可以独立使用，构建时随应用分发。

| Skill | 工具 | 典型请求 |
| --- | --- | --- |
| [course-lookup](.agent/skills/course-lookup/SKILL.md) | `resolve-course` | 查上周某门课的回放，按班级和节次列出 |
| [course-slides](.agent/skills/course-slides/SKILL.md) | `capture-course-materials` | 生成带时间定位的课件，对照官方字幕 |
| [course-audio](.agent/skills/course-audio/SKILL.md) | `capture-course-audio` | 核对某一节从 02:00 开始的 30 秒讲解并标注来源 |

使用已有校园登录和当前账号可访问的课程。先确认教学班，再按日期和当天完整节次定位。跨班比较要核对实际讲授主题。没有官方字幕时，可以按投屏定位候选时间，再用短录音核实。保留采样时刻和来源，区分画面、口述与推断。

从源码使用时，先配置校园会话并运行 `uv sync --extra media`。以下为虚构的 JSON 请求，每次将一行通过标准输入交给 `uv run --extra media seudaily-tool`。将示例值替换为前一步的实际结果。

```jsonl
{"action":"search-courses","payload":{"query":"示例课程"}}
{"action":"list-course-sessions","payload":{"courseName":"示例课程","teacherName":"示例教师"}}
{"action":"find-course-session","payload":{"courseName":"示例课程","teacherName":"示例教师","courseDate":"2030-01-01","weeklyPeriods":[1,2]}}
{"action":"capture-course-session","payload":{"courseName":"示例课程","teacherName":"示例教师","courseDate":"2030-01-01","weeklyPeriods":[1,2],"needSubtitle":true,"needPpt":true,"keepMedia":false}}
{"action":"capture-course-audio","payload":{"courseId":42,"startSec":120,"durationSec":30,"output":"official"}}
```

### 如何选择课堂讲解的核对方式

[course-audio](.agent/skills/course-audio/SKILL.md) 先查指定时段的官方字幕。缺少字幕且用户尚未指定方式时，助手会根据可用工具推荐方案并询问。只看大意可以先对照课件。需要核实原话时，可选支持音频的模型直接听取、使用已配置的本地识别、授权云端转写，或导出短片段自行回听。无需为了使用技能安装 Whisper。云端转写需要单独的服务和授权，不属于下方的自动回退路径。

`capture-course-audio` 支持四种 `output`。文字结果在 `data.transcript` 中，按整节回放时间标记起止，`data.source` 区分官方字幕和本地转写。先取 30 到 60 秒，长文本被截断时分段读取。

| output | 行为 |
| --- | --- |
| `text` | 优先返回时间相交的完整官方字幕。区间内没有有效字幕时尝试本地识别 |
| `official` | 只读取官方字幕，不下载音频 |
| `local` | 跳过字幕，直接用本地 Whisper 复核片段，适合字幕只有部分覆盖时 |
| `wav` | 导出音频文件，兼容省略 output 的旧请求 |

本地识别需要媒体依赖、PATH 中的 [whisper-cli](https://github.com/ggml-org/whisper.cpp) 和多语种模型文件。将 `SEUDAILY_WHISPER_MODEL` 设为本机模型的绝对路径，例如 `/path/to/ggml-small.bin`，重启应用。直接使用 Python CLI 时请在进程环境中设置此变量。无需给聊天模型配置音频输入。未配置本地识别时仍可读官方字幕。

文字模式不会自动下载模型或将音频发送到云端 ASR。临时 WAV 和识别 JSON 在成功、取消或失败后自动清理。返回的文字会进入当前模型上下文，使用远程模型时也会发送给该模型。自动转写可能误识别数字、术语和否定词，引用时注明来源。

音频使用定位结果中 `session.lessons` 对应节次的 `courseId`，不要传教学班的 `teclId`。每节从零秒起算，单次时长为 1 到 300 整秒。优先使用投屏的音轨，无音轨时尝试其他视角。WAV 模式的结果保存在 `exports/audio/`，格式为 16 kHz 单声道 WAV，接近结尾时以返回的 `durationSec` 为准。核对完毕只清理本次生成且无需保留的文件，勿提交课程内容、签名地址或登录信息。

### 课件抽帧与时间定位

按课次提取 PPT 时，优先使用学校提供的 PDF。没有官方切片时，程序优先选择投屏视频（第 5 路），每 10 秒采样一次，通过 HTTP Range 读取 MP4 索引和解码需要的片段。仅提取 PPT 时不会保存整段视频。服务器不支持分片时，程序会停止抽帧。实际流量取决于采样间隔、码率和关键帧间距。

OpenCV 跳过黑屏，并将采样帧与上一张保留的图片比较。课次提取默认保留变化面积超过 1% 的画面。短暂出现的页面或细小改动可能漏掉。

本地生成的 PDF 可从书签跳转到各页。每页的 `/SEUVideoTimeMs` 是该帧相对视频开始的毫秒数，表示采样时刻，翻页可能发生得更早。按课次提取时还会写入 `/SEUCourseId`，后续可用它重新获取播放地址。PDF 不保存签名链接。已存在的 PDF 和学校原版 PDF 保持原样。

### 对齐投屏文字与官方字幕

获取官方字幕时，除原来的 TXT 外，还会保存 `*_transcript.json`。其中 `startMs`、`endMs` 是官方字幕的起止毫秒数。再次请求旧字幕时可以补齐时间信息，已编辑的 TXT 会保留。

在装有 Swift 的 macOS 上，按课次提取带时间戳的投屏 PDF 时，程序通过本机 Vision 识别中英文，保存 `*_alignment.json`。每页从采样时间延续到下一页，最后一页的结束时间为空。跨页字幕只归到重叠时间最长的一页，重叠相同时取较早页。没有可用时间的字幕放在 `unmatched`。时间匹配不能保证字幕讲述的内容与当前画面一致，公式和图表需核对原图。

没有官方字幕时可以先单独提取 PPT。稍后重新请求官方字幕时，程序复用已有的页面文字，更新对齐结果。此步骤不需要 ASR。学校直接导出的无时间戳 PDF 暂不参与对齐。

## 从源码开发

```bash
git clone https://github.com/miunerofrade/SEUdaily.git
cd SEUdaily
npm ci
uv sync --frozen
cp .env.example .env
npm run build
node bin/seudaily.mjs --data-dir "$PWD"
```

构建后执行 `npm link --ignore-scripts`，即可直接使用 `seudaily` 和所有子命令，无须加 `uv run`。继续使用仓库内的数据时，可在当前终端执行 `export SEUDAILY_DATA_DIR="$PWD"`，或每次传入 `--data-dir "$PWD"`。修改源码后重新执行 `npm run build`。

源码兼容入口 `uv run seudaily` 仍可使用，默认保留仓库数据。独立开发后端与网页可运行 `npm run dev` 和 `npm run dev:web`；Vite 仅用于开发。

```bash
npm run typecheck
node --import tsx --test tests/*.mjs
uv run --frozen pytest -q
npm run test:distribution
```

`main` 统一维护 CLI、Web 与公共核心，旧 `cli` 分支已合入，旧 `dev` 停止维护。GitHub Actions 验证 Windows、macOS、Linux，以及 Node 22/24 和 Python 3.11/3.12/3.13 的组合。

更多信息：[分发说明](https://github.com/miunerofrade/SEUdaily/blob/main/docs/distribution.md) · [发布维护](https://github.com/miunerofrade/SEUdaily/blob/main/docs/npm-release.md)。

## 许可证

SEUdaily 自有代码采用 [MIT](https://github.com/miunerofrade/SEUdaily/blob/main/LICENSE)。发布包保留打包依赖的第三方许可证声明；VPN 核心及其他第三方软件遵循各自许可证，见 [第三方声明](https://github.com/miunerofrade/SEUdaily/blob/main/THIRD_PARTY_NOTICES.md)。

### 微信接入与会话

执行 `seudaily wechat`，在 TUI 扫码接入；或运行 `seudaily web`，点击“微信”在浮层扫码和输入手机验证码。命令自动复用或启动常驻后端，退出界面后继续收发。普通文字进入当前 Agent 会话；发送 `/help` 查看 `/new`、`/sessions`、`/use`、`/context`、`/history`。会话管理不需要模型配置，文字聊天使用已有模型设置；微信直接发送文件会保存到资料库并自动索引，收件确认不调用聊天模型；微信图片、语音、视频尚未接入。接入资格及真实账号测试需本人完成。操作、存储与恢复说明见 [docs/wechat.md](docs/wechat.md)。

服务管理：`seudaily ps` 列出运行中的 SEUdaily 后端；`seudaily stop --port 4111` 或 `seudaily stop <PID>` 只停止选定的一个服务。旧版后端也可以查看和停止，不要求版本或数据目录与当前 CLI 一致。源码用户可用 `seudaily wechat --data-dir "$PWD"` 保留仓库中的原有数据。所有子命令均通过 npm 的 `seudaily` 入口运行。

微信与终端均支持 `/permission` 查看模式，`/permission normal|full|extra` 切换并持久保存共享权限。微信待审批操作会显示四位短码，可回复“确认 短码”或“取消 短码”（兼容旧编号的开头或末尾至少四位），也支持 `/approve 编号`、`/deny 编号`。学期默认总周数为 16，只设置起始日期时不修改其他字段。

### 网页与通知资料的来源目录

资料库首次进入仅显示分类目录，不默认选中或展开文件；点击分类后逐层展开。资料搜索默认收起，可通过右上角“搜索资料”按钮打开；不额外展示索引文件列表，原文件仍在资料库中浏览。网页资料按“网页与通知 → 机构/网页来源 → 文件”浏览。通知源配置中的 `name` 用于显示机构名称，如教务处、计软智学院；其他网页以域名作为来源。文件元数据记录结构化 `source: {id, name}`、`sourceUrl`、原名称、哈希和文件路径，不需要新增数据库表。

原文件保存在实际数据目录的 `.seudaily/web-files/files/<来源域名>/<内容哈希>.<扩展名>`；对应的 URL 元数据在 `.seudaily/web-files/metadata/`。例如教务处文件保存在 `files/jwc.seu.edu.cn/`，计软智学院文件保存在 `files/cse.seu.edu.cn/`；无法识别来源的旧文件保存在 `files/unclassified/`，界面显示“未分类”。

读取资料库时，兼容层将旧的平铺文件迁移到来源目录，并原子更新元数据路径：先复制并校验内容，完成所有引用更新后才删除旧位置；冲突或损坏的记录保留原文件。迁移可以重复执行，无需联网或重新解析附件。已删除的原文件不会因迁移而恢复。上传文件、会话数据库、通知抓取缓存与 RAG 索引继续使用各自的存储位置。
