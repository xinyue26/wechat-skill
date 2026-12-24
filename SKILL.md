---
name: wechat-skill
description: Operate the Windows WeChat/Weixin desktop client directly from a pure Codex skill using bundled pyweixin automation and a skill-local Python runtime. Use when asked to install or repair the WeChat skill, send WeChat messages, summarize or export recent chat history, find groups by members, inspect group membership, download recent chat images/media, build portable offline HTML archives, transcribe voice messages through WeChat, or troubleshoot local WeChat desktop automation without MCP.
---

# Wechat Skill

Use this skill for local Windows WeChat/Weixin desktop automation. This is a pure skill: do not use an MCP server, do not configure `mcp_servers.wechat`, and do not require a Codex restart after install.

Before running UI automation, tell the user not to interact with WeChat until the task finishes.

## Default archive delivery

Chat-record exports default to one self-contained offline HTML file. Do not create Word, PDF, CSV, or separate attachment packages unless the user explicitly requests them. Keep extraction JSON, mappings, checks, and other processing artifacts inside the delivery directory's `修改日志` folder rather than offering them as additional deliverables.

Embed pictures, videos, and downloadable files in their corresponding chat bubbles with the sender and original send time. Prefer WeChat's voice-to-text results under the corresponding voice messages; separate audio files are not required. Preserve unavailable/failed transcripts honestly. Verify that copying only the HTML to another folder preserves pictures, attachment downloads, and video resources.

## Install Or Repair

Run the bundled installer to create a skill-local venv and install only the Windows automation dependencies. The installer also removes the legacy `[mcp_servers.wechat]` block from `~/.codex/config.toml` if it exists.

```powershell
$skill = "$HOME\.codex\skills\wechat-skill"
python "$skill\scripts\install_wechat_skill.py"
```

Runtime variables for task commands:

```powershell
$env:PYTHONIOENCODING='utf-8'
$skill = "$HOME\.codex\skills\wechat-skill"
$py = "$skill\.venv\Scripts\python.exe"
$task = "$skill\scripts\wechat_task.py"
```

Check readiness:

```powershell
& $py $task import-check
& $py $task readiness
```

Prerequisites:

- Windows WeChat/Weixin 4.1+ must be installed.
- `Weixin.exe` must be running and logged in before automation.
- Registry key should exist: `HKCU\Software\Tencent\Weixin`.

## Send Messages

For requests like "给 Example Friend 发微信说 ...":

```powershell
& $py $task send-message --to "Example Friend" --message "你作业做好了吗" --search-pages 0 --delay 0.5
```

If the command returns `"status": "ok"`, report that the send command completed. Do not invent delivery or read status.

For several messages to one chat:

```powershell
& $py $task send-messages --to "Example Friend" --message "第一条" --message "第二条" --search-pages 0 --delay 0.5
```

For one message to several chats:

```powershell
& $py $task send-to-many --to '["Example Friend","Example Teammate"]' --message "同一条消息" --delay 0.5
```

## Find Groups

When the user describes a group by people in it instead of an exact group name, first list common groups with one named member:

```powershell
$out = Join-Path (Resolve-Path '.').Path "wechat_outputs\common_groups.json"
& $py $task common-groups --member "Example Teammate" --search-pages 0 --out $out
```

Inspect likely candidates:

```powershell
$out = Join-Path (Resolve-Path '.').Path "wechat_outputs\group_members.json"
& $py $task group-members --group "GROUP_NAME" --search-pages 0 --out $out
```

If multiple groups match the described members, ask the user to choose. If the user chooses "the first one", use the first matching candidate from the last enumerated list.

## Download Images Or Media

Use `save-images` when the user asks for images. It performs a wider media scan, then copies only image files into a clean folder.

```powershell
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$out = Join-Path (Resolve-Path '.').Path "wechat_outputs\images_$stamp"
& $py $task save-images --chat "GROUP_OR_CHAT_NAME" --number 10 --scan-number 25 --search-pages 0 --out $out
```

Use `save-media` when the user asks for images and videos together:

```powershell
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$out = Join-Path (Resolve-Path '.').Path "wechat_outputs\media_$stamp"
& $py $task save-media --chat "GROUP_OR_CHAT_NAME" --number 25 --search-pages 0 --out $out
```

If fewer files are saved than requested, report the actual count and folder.

## Summarize Recent Chat

Export JSON first, then summarize from the saved file. Prefer `dump-chat` because it includes timestamps.

```powershell
$stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$out = Join-Path (Resolve-Path '.').Path "wechat_outputs\example_group_chat_$stamp.json"
& $py $task dump-chat --chat "Example Group Chat" --number 80 --search-pages 0 --out $out
```

Summaries should include message count, time range, main topics, decisions, asks, plans, and action items. Mention media only as placeholders unless the user asks to inspect or download it.

Use `pull-messages` only when the chat-history window path fails:

```powershell
$out = Join-Path (Resolve-Path '.').Path "wechat_outputs\recent_messages.json"
& $py $task pull-messages --chat "CHAT_NAME" --number 50 --search-pages 0 --out $out
```

## Troubleshooting

- `NotFoundError` locating main window: check that the visible main window title is `WeChat`; bundled `pyweixin\WeChatTools.py` searches `微信`, `WeChat`, then `Weixin`.
- Cannot find sidebar tab: bundled `pyweixin\Uielements.py` has a main tab selector that accepts `微信|Weixin|WeChat`.
- `UnicodeEncodeError`: set `$env:PYTHONIOENCODING='utf-8'`.
- Search misses a chat: try `--search-pages 5`; if there are still multiple possible groups, enumerate candidates and ask the user to choose.
- If legacy MCP tools still appear in the current Codex session after conversion, restart Codex once to unload the old server; future skill use should run only `scripts\wechat_task.py`.

## Portable HTML archives and voice transcription

For chat archive requests, default to `scripts/export_portable_html.py` unless the user explicitly chooses another format. It embeds all explicitly mapped attachment bytes in one HTML file, with chat bubbles, senders, timestamps, search, image zoom, PDF preview/download, and video controls. It does not read WeChat itself. Never infer media associations from directory enumeration order; use verified message-to-file mappings.

```powershell
& $py "$skill\scripts\export_portable_html.py" "messages.json" --out "chat_v2.0_portable.html"
```

Input JSON schema (paths may be absolute, or relative to the input JSON):

```json
{
  "title": "Chat archive",
  "self_name": "My display name",
  "messages": [
    {
      "id": 1,
      "sender": "Contact display name",
      "timestamp": "2026-07-17 16:57",
      "type": "voice",
      "text": "Voice message, 6 seconds",
      "transcript": "Actual text returned by WeChat",
      "attachments": []
    },
    {
      "id": 2,
      "sender": "Contact display name",
      "timestamp": "2026-07-17 17:00",
      "type": "image",
      "text": "Image",
      "attachments": [{"path": "images/photo.jpg", "name": "photo.jpg"}]
    }
  ]
}
```

Provide messages in chronological order, preserving the original order within the same minute. Types include `text`, `image`, `video`, `voice`, and `system`. A voice transcript is separate from its original marker. Missing files fail the build rather than producing broken links. The HTML contains no source paths, and archive rendering has no network dependencies; optional map-search links connect only when clicked. PDF preview and video codec support depend on the browser; embedded originals remain downloadable. Test relocation by copying only the HTML to a different folder and verifying images and an attachment download.

For an authorized voice message, use the WeChat UI conversion helper:

```powershell
& $py "$skill\scripts\transcribe_voice.py" --chat "Exact contact remark" --timestamp "2026-07-17 16:57" --out "voice_result.json"
```

The helper locates the message in history, chooses `定位到聊天位置`, then uses the main chat's `语音转文字` menu. The history menu alone may omit conversion. It reads an existing transcript when present. Check that the specified minute identifies a single voice message in the exported records before calling. If multiple voices are visible after locating, the helper stops instead of guessing. Conversion is bounded to 35 seconds. Preserve failures as untranscribed; never invent text, extract cryptographic keys, or change system audio settings.

Tested locally on WeChat 4.2.1.57: one 6-second voice transcript and a 304-message portable archive with 64 images, four PDFs, and one video. This does not establish compatibility with every WeChat release, language, or voice-message layout.

## Location / map cards

Preserve native location messages as structured `type: "location"` records. Include their original text, sender, timestamp, and a verified WeChat UI card snapshot. Do not identify locations solely because their text starts with “位置”; inspect the native message class as ordinary text can use the same prefix.

The portable exporter accepts this optional field on a location message:

```json
"map_card": {
  "path": "location-message-snapshot.png",
  "viewport": [110, 32, 247, 162],
  "note": ""
}
```

The viewport is `[left, top, width, height]` in source-image pixels. Use the actual snapshot's measured card bounds; the numbers above apply only to the verified 1920-by-206 history-row captures from this task. The exporter preserves the original screenshot bytes and shows the map card through CSS clipping; it embeds the snapshot inside the single HTML. Dedicated map-card resources do not inflate the attachment-message count. The “位置分享” filter shows location messages separately.

If the original card's map tiles are unloaded, preserve that condition and label it rather than drawing a replacement. Retain native coordinates or a navigation URL only when actually obtained and verified. Do not turn an address-search URL into an asserted original location. Offline card snapshots do not provide interactive navigation. Verify message/card correspondence and single-file relocation.

When the user asks for clickable maps equivalent to WeChat, a screenshot-only card is insufficient. Obtain and verify the original point coordinates or share URI before labeling a link as the original location. When the user accepts address-search navigation, use saved address text if no verified original point URI is available. Label it as an address search and do not claim that its result is the original point. If a later request requires original coordinates specifically, do not substitute search.

## Clickable map cards using saved addresses

When address-based navigation is requested or accepted for the current task, add `search_query` and optional `search_region` to `map_card`:

```json
"map_card": {
  "path": "location-message-snapshot.png",
  "viewport": [110, 32, 247, 162],
  "search_query": "Full address followed by place name",
  "search_region": "City or county name"
}
```

Build the query only from the verified text of that native location message. The exporter URL-encodes the query and uses the documented Baidu Maps web place/search URI with `output=html`. The card image and “按地址打开地图” link open a new tab with `noopener noreferrer`. “查看卡片截图” retains independent offline access. Show that map search requires a network and may differ from the original WeChat point; do not invent coordinates. Without `search_query`, retain the non-navigating snapshot behavior.

Official URI reference: https://lbs.baidu.com/docs/webapi/mapadjustment/uri/web . Test all outgoing card URL parameters and new-tab navigation; check one real provider load, preserve offline attachment behavior, and verify a relocated HTML. Tested: nine location links, plus a live search successfully displayed 富宁柏宏宾馆 for its saved address.


## Merged / forwarded chat-record cards

When an authorized archive contains a merged-forward card, read [references/forwarded-records.md](references/forwarded-records.md). Expand the native detail rather than exporting only its preview. Use `scan_history_date.py` for a verified exact-contact date index and `extract_forwarded_records.py` for its inner messages and native media. Feed the resulting `children` into `export_portable_html.py` for nested expandable chat bubbles and descendant search. Preserve outer forwarding time separately from original inner send times; verify sender-header OCR and report voice-only text placeholders honestly.
