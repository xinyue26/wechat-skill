# 来源与第三方代码

## WeChat Skill 基础包

原基础包 README 的项目地址为 https://github.com/dingdinghzq/wechat-skill 。本发布包保留其 LICENSE 原文，其中版权声明为 Copyright (c) 2026 Jason Hong。未替换原作者姓名或删除许可条款。

## 随包 pyweixin

`vendor/pyweixin/` 的模块说明指向 https://github.com/Hello-Mr-Crab/pywechat ，源文件保留作者及贡献者注释。本发布包保留这些代码与注释，不声称这些模块为本仓库原创。上游项目及各依赖的许可、权利声明分别适用。

## Python 依赖

安装器通过 pip 安装 pywinauto、PyAutoGUI、pywin32、psutil、Pillow 等依赖；虚拟环境和第三方二进制依赖不随本仓库发布。完整依赖列表以 `scripts/install_wechat_skill.py` 为准。
