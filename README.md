# WeChat Skill

**把微信聊天、合并转发和对应附件，整理成一个可离线迁移的 HTML。**

面向 Windows 微信 / Weixin 桌面客户端的 Codex Skill。通过本机界面自动化读取用户授权的消息，保留发送人、原始时间和消息层级，将图片、视频、PDF 及其他文件嵌入对应聊天气泡。复制一个 HTML，就能一起带走已归档的内容和附件。

当前发布版本：**v2.1**。支持普通聊天、合并转发明细、微信语音转文字、地图卡截图及地址搜索跳转。无需 MCP 服务，不需要提取微信数据库密钥。

[安装](#安装) · [使用](#使用) · [离线示例](examples/demo.html) · [更新记录](CHANGELOG.md) · [技能入口](SKILL.md)

## 效果预览

以下为导出界面经打码处理后的效果图。联系人、聊天正文、日期、二维码与编号、附件名和地图位置等信息已遮挡；黑色区域仅用于隐私保护，实际归档会保留已取得的原始内容。

| 合并转发与内嵌附件 | 语音转文字 | 地图卡与地址跳转 |
| --- | --- | --- |
| <img src="docs/images/forward_v2.1_redacted.png" alt="已打码的合并转发及内嵌附件界面" width="240"> | <img src="docs/images/voice_v2.1_redacted.png" alt="已打码的语音转文字界面" width="240"> | <img src="docs/images/map_v2.1_redacted.png" alt="已打码的地图卡与地址跳转界面" width="240"> |

- 合并转发：按层级展开内部原始消息，并在对应气泡中查看或保存附件。
- 语音转文字：在原语音消息下显示已取得的微信转写内容，支持筛选语音消息。
- 地图卡：保留卡片截图，并提供“按地址打开地图”和“查看卡片截图”入口。

## 功能

| 功能 | 行为与边界 |
| --- | --- |
| 单文件 HTML | 图片、视频与文件以原始字节内嵌，移动 HTML 后仍可查看或保存附件 |
| 合并转发 | 打开原生明细，读取内部文字、图片和可访问附件；支持嵌套展开及内部搜索 |
| 原始时间与人员 | 区分外层转发时间和内部消息时间；保存发送人，不按文件名推测发生时间 |
| 语音转文字 | 优先调用微信自身“语音转文字”，将已取得的文字显示在对应语音下 |
| 地图卡 | 保存原始卡片截图和地址；可按地址打开网页地图，清楚区分地址搜索与原始定位点 |
| 附件查看 | 图片放大、PDF 预览及下载、视频控件；预览效果受浏览器和视频编码支持影响 |
| 检索 | 按文字、人员、日期或文件名搜索，筛选语音、位置分享和合并转发 |
| 其他微信操作 | 按明确指令发送消息、查共同群聊、读取群成员、保存近期图片和媒体 |

归档任务只读取明确授权的联系人和范围。发送消息属于独立操作，导出不会顺带发送消息。无法取得的媒体或转写保留原因，不能补写缺失内容。

## 环境

- Windows 10 / 11。
- 支持本地技能的 Codex 桌面版或 CLI。
- Python 3.10 以上；本次发布的离线生成器在 Python 3.12 下检查。
- Windows 微信 / Weixin 4.1+，执行界面操作前已登录。
- 初始化需要联网安装 Python 依赖，离线 HTML 生成器仅用 Python 标准库。

既有实际使用验证版本为 **微信 4.2.1.57**。其他微信版本、语言、缩放比例或窗口布局可能需要适配，不承诺跨版本全量兼容。运行界面自动化时，请暂时不要操作微信。

## 安装

### 使用 Git

在 PowerShell 执行：

```powershell
$wechatSkillDir = Join-Path $env:USERPROFILE '.codex\skills\wechat-skill'
git clone https://github.com/xinyue26/wechat-skill.git $wechatSkillDir
python "$wechatSkillDir\scripts\install_wechat_skill.py"
```

若配置了 `CODEX_HOME`，将技能目录改为该目录下的 `skills\wechat-skill`。已有同名技能时先备份，不要直接覆盖自己的改动。

### 使用 ZIP

1. 在 GitHub 点击 **Code → Download ZIP**，解压。
2. 将仓库文件夹重命名为 `wechat-skill`，放到 `%USERPROFILE%\.codex\skills\`。
3. 在 PowerShell 执行上述 `install_wechat_skill.py`。

安装器在技能内建立 `.venv` 并使用随包提供的 `vendor/pyweixin`。**它还会移除 Codex 配置中旧的 `[mcp_servers.wechat]` 区块**；迁移旧配置前建议自行备份。无需新建 MCP 服务。

### 不读取聊天的环境检查

```powershell
$env:PYTHONIOENCODING = 'utf-8'
$wechatSkillDir = Join-Path $env:USERPROFILE '.codex\skills\wechat-skill'
$wechatPython = Join-Path $wechatSkillDir '.venv\Scripts\python.exe'
$wechatTask = Join-Path $wechatSkillDir 'scripts\wechat_task.py'
& $wechatPython $wechatTask import-check
& $wechatPython $wechatTask readiness
```

`import-check` 只检查自动化包加载，`readiness` 检查进程和注册表；两者都不代表已完成实际聊天导出。

## 使用

安装后在 Codex 中直接说明联系人、日期范围和输出要求，例如：

```text
用 $wechat-skill 导出“联系人完整备注”的今天聊天记录，包含合并转发里面的具体消息。
做成单文件 HTML，保留图片、视频和文件；语音优先转文字，地图卡保留地址和可点击跳转。
先核对联系人，导出完成后不要发送消息。
```

也可以只总结近期消息：

```text
用 $wechat-skill 总结“项目群”的最近80条消息，列出事项、决定和待办。
```

**数据提取和 HTML 生成是分开的流程。** `export_portable_html.py` 只处理已核对的 JSON 与附件，不读取微信。群聊导出、合并转发或媒体关联可能需要代理按技能说明分步核对，不能把所有窗口布局都视为一条通用导出命令。

## 先试离线示例

仓库的 [examples/demo.json](examples/demo.json) 使用完全虚构的联系人和内容，演示普通消息、附件、语音文字及两层合并转发。生成时不打开微信：

```powershell
python .\scripts\export_portable_html.py .\examples\demo.json --out .\examples\demo.html
```

下载 [examples/demo.html](examples/demo.html) 后用浏览器打开。只移动这个 HTML，示例附件仍可保存。GitHub 源码页面本身不运行 HTML；需要下载到本地后打开。

## 常用脚本

| 入口 | 用途 |
| --- | --- |
| `scripts/install_wechat_skill.py` | 初始化独立运行环境 |
| `scripts/wechat_task.py` | 发送、普通消息读取、群查询、图片和媒体保存 |
| `scripts/scan_history_date.py` | 在已核实的聊天记录窗口按日期读取索引 |
| `scripts/extract_forwarded_records.py` | 打开合并转发卡片并提取原生明细、附件和发送人截图 |
| `scripts/transcribe_voice.py` | 定位指定语音并尝试微信自身语音转文字 |
| `scripts/export_portable_html.py` | 根据核实后的消息和附件对应 JSON 生成单文件 HTML |
| `scripts/ocr_text.ps1` | 使用 Windows OCR 辅助识别原生发送人标题截图 |

合并转发的具体流程、发送人核对和中断恢复见 [references/forwarded-records.md](references/forwarded-records.md)。HTML 输入和地图卡字段见 [references/archive-format.md](references/archive-format.md)。

## 导出边界

- 已嵌入的附件可以离线保存；微信尚未下载、原生明细不可访问或已经缺失的内容不能恢复。
- 普通文字形式的 `[语音] 8"` 只有占位符，没有音频时无法转写。
- 未识别的转发发送人需核对原生标题或截图，不能按消息内容猜测姓名。
- 地图截图可离线查看；地址搜索需要网络，结果不保证等于微信原始定位点。
- 视频、PDF 内嵌不等于所有浏览器都支持预览，原始文件仍可下载。
- Base64 内嵌会使 HTML 大于附件原始总大小，大量视频可能让页面较大。
- 本次发布检查使用匿名样例进行离线生成、嵌套结构和附件字节核查，没有为发布重新读取真实聊天。

## 隐私和问题反馈

导出的 HTML 包含原始聊天与附件，应当按原资料的保密要求保存和分享。仓库不包含真实聊天、账号数据、虚拟环境或本地运行日志。

反馈问题请提供微信版本、Windows 版本、显示缩放、所运行的脚本和去除隐私后的错误信息。不要公开账号凭据或原始私人聊天。界面操作失败时，先核对窗口和联系人，再在明确范围内重试。

## 来源与许可

本项目整理并扩展本地使用的 WeChat Skill。相关上游包括 [dingdinghzq/wechat-skill](https://github.com/dingdinghzq/wechat-skill) 和 [Hello-Mr-Crab/pywechat](https://github.com/Hello-Mr-Crab/pywechat)。保留既有版权声明和源文件作者信息，详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 与 [LICENSE](LICENSE)。本项目不是腾讯或微信官方产品。
