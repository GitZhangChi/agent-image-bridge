# Agent Image Bridge

[English](README.md) · **简体中文**

**截图在 Mac 上，编程助手却在另一台机器上。** 通过 SSH 按需取回一张图片，让助手读取本地 PNG 路径。macOS 还可以用 Apple Vision 离线提取文字和坐标。无需常驻进程或剪贴板监听。

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)](scripts/image-bridge.py) [![MIT](https://img.shields.io/badge/license-MIT-24734B)](LICENSE) [![Agent Skill](https://img.shields.io/badge/Agent-SKILL.md-6741A5)](SKILL.md)

~~~text
来源 Mac              SSH             助手所在机器
clipboard / PNG  ──────────────►  /tmp/<uuid>.png
                                      │
                                      └── JSON · path + SHA-256 + bytes
~~~

## 快速开始

使用 Python 3.10 或更高版本。Python 脚本只依赖标准库。以下命令适用于 Bash 或 Zsh。

~~~sh
git clone https://github.com/GitZhangChi/agent-image-bridge.git
cd agent-image-bridge
~~~

把截图放到当前目录，先在本地运行。此命令不会访问其他机器或读取剪贴板。

~~~sh
python3 scripts/image-bridge.py ./screenshot.png
~~~

返回的 `path` 位于 `host` 所指的机器上。以下为下方单像素示例的输出，主机名和文件名已替换。

~~~json
{
  "host": "studio",
  "path": "/tmp/example.png",
  "sha256": "431ced6916a2a21a156e38701afe55bbd7f88969fbbfc56d7fe099d47f265460",
  "bytes": 68
}
~~~

<details>
<summary>没有截图或 SSH 环境时，点此生成测试图片</summary>

~~~sh
demo=$(mktemp -d)
python3 - "$demo/pixel.png" <<'PY'
from pathlib import Path
import base64, sys
Path(sys.argv[1]).write_bytes(base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
))
PY
python3 scripts/image-bridge.py "$demo/pixel.png"
~~~

</details>

## 选择来源和目标

将 `studio` 换成 `~/.ssh/config` 中可信的 SSH 别名。先核对主机身份并确认免交互登录可用。用户名和端口写在 SSH 配置中，`--from` 或 `--to` 后只填别名。

| 任务 | 在仓库根目录执行 |
| --- | --- |
| 读取本机 Mac 剪贴板一次 | `python3 scripts/image-bridge.py --clipboard` |
| 取回指定文件 | `python3 scripts/image-bridge.py --from studio /tmp/chart.png` |
| 取回远端 Mac 剪贴板图片 | `python3 scripts/image-bridge.py --from studio --clipboard` |
| 发送本地图片 | `python3 scripts/image-bridge.py --to studio ./chart.png` |

**远端剪贴板设置**。在来源 Mac 上将仓库克隆到 `~/agent-image-bridge`。SSH 会话需要能调用 Python、Swift 并访问目标剪贴板。若装在其他目录，在调用端将 `BRIDGE_REMOTE_SCRIPT` 设为远端 `scripts/image-bridge.py` 的绝对路径。

## macOS 离线文字识别

~~~sh
swift scripts/macos-ocr.swift ./screenshot.png
swift scripts/macos-ocr.swift --json ./screenshot.png
~~~

Swift 需要 macOS 开发工具。[Vision 脚本](scripts/macos-ocr.swift) 使用简体中文、繁体中文和英文识别。JSON 包含图像尺寸、文本行和字符框。`[x,y,width,height]` 以左上角为原点，单位为像素。框可能重叠或缺失，遮挡敏感内容后请目视复核。

## 排查与隐私

- **SSH 不可用**。用 `ssh -o BatchMode=yes studio true` 检查连接。推送还要求目标机有 `/usr/bin/shasum`。
- **PNG 无效**。工具检查 PNG 结构与数据块 CRC。Linux 请使用 PNG，macOS 可通过 `sips` 转换部分其他格式。
- **文件保留**。读取远端剪贴板会在两台机器的 `/tmp` 留下副本。仅传输获授权的图片，用完后按具体文件路径处理。

## 作为 Agent 技能使用

支持 [SKILL.md](SKILL.md) 的助手可以直接加载整个仓库。下面以用户级技能目录为例。已克隆仓库时，也可以将现有目录链接到技能目录，保留同级的 `scripts/`。

~~~sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/GitZhangChi/agent-image-bridge.git "$HOME/.agents/skills/agent-image-bridge"
~~~

> 只取回 SSH 别名 `studio` 上的 `/tmp/chart.png`，返回本地路径和校验值，不读取剪贴板。

## 测试与反馈

~~~sh
python3 scripts/test-image-bridge.py
~~~

[提交问题](https://github.com/GitZhangChi/agent-image-bridge/issues/new)时请附上操作系统、Python 版本和传输方向及脱敏后的错误信息。请先移除隐私信息。

如果这个工具帮你解决了问题，欢迎给项目点个 Star。 · [MIT](LICENSE) © GitZhangChi
