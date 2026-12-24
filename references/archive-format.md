# HTML 输入和附件对应

`export_portable_html.py` 接收一个 JSON 文件，相对路径以该 JSON 所在目录为基准。它不读取微信，不调用语音识别服务。

```json
{"title":"聊天归档","self_name":"我","messages":[{"id":"m1","sender":"示例联系人","timestamp":"2026-01-01 09:00","type":"text","text":"正文","attachments":[{"path":"note.txt","name":"附件.txt"}]}]}
```

附件必须明确关联原消息。不存在的附件会使生成失败，不能按目录顺序猜配。每条消息保留 `id`、`sender`、`timestamp`、`type`、`text`。`attachments` 为文件数组；文件按原始字节嵌入，重复内容可复用资源。

`type: "voice"` 可携带 `transcript`；只有实际取得的微信转写结果才能填入。`voice_placeholder` 用于仅有语音时长文字而无音频的转发项目，可用 `unavailable` 记录具体缺失情况。

`type: "forward"` 可携带 `forward_title` 与 `children`。子项结构与普通消息相同，保留原始时间；外层转发时间不能替代子项时间。最多支持八层向下嵌套，超过会停止。

## 地图卡

原生位置消息使用 `type: "location"`，原始地址放在 `text`。`map_card` 包含原始截图 `path` 及截图内卡片视口 `[left,top,width,height]`；视口按实际截图测量。

```json
{"path":"map.png","viewport":[0,0,247,162],"search_query":"核实后的完整地址 地点名","search_region":"所属城市"}
```

原始截图不改变；HTML 使用 CSS 显示卡片区域。任务接受地址搜索时才填写 `search_query`；导出器构造百度地图地址搜索链接。它不是原始微信定位 URI，也不推断坐标。没有查询文本时，仅提供离线截图。

## 查看

生成的 HTML 可直接由浏览器打开。图片支持放大、PDF 支持浏览器预览和原件下载；视频支持浏览器原生控件。查看依赖本文件中的内嵌资源，不请求远程脚本；地图跳转是用户主动点击后的联网动作。
