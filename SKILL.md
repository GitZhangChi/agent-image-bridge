---
name: agent-image-bridge
description: "Transfer PNGs over SSH, read a Mac clipboard on demand and run offline OCR with Apple Vision. 按需获取指定图片或 Mac 剪贴板，校验 PNG 并输出路径和 SHA-256。可在 Mac 上离线提取文字和坐标。"
---

# agent-image-bridge

Run from the skill directory. Replace sample arguments with user-provided paths or inputs. Resolve relative input paths before changing directories. Ask before overwriting existing files or sharing data externally.

~~~sh
python3 scripts/image-bridge.py ./screenshot.png
python3 scripts/image-bridge.py --from studio --clipboard
python3 scripts/image-bridge.py --to studio ./screenshot.png
swift scripts/macos-ocr.swift --json ./screenshot.png
~~~

Use trusted SSH aliases with noninteractive login. For remote clipboard reads, clone into ~/agent-image-bridge on the source Mac or set BRIDGE_REMOTE_SCRIPT to its absolute remote script path. Push requires shasum. Swift and Vision require macOS with developer tools. OCR boxes use pixels from top left and may overlap or be missing.

仅在用户明确指定时读取剪贴板或传输文件。输出保留在 /tmp，远程剪贴板会在来源 Mac 上也留下副本。请自行管理这些文件。

Report the result, any output path and limitations. Do not claim success when a command fails.
