# Agent Image Bridge

**English** · [简体中文](README.zh-CN.md)

**The screenshot is on your Mac. Your coding agent is on another machine.** Pull a single image over SSH and give the agent a local PNG path. On macOS, Apple Vision can also extract text and coordinates offline. No clipboard watcher or background service.

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)](scripts/image-bridge.py) [![MIT](https://img.shields.io/badge/license-MIT-24734B)](LICENSE) [![Agent Skill](https://img.shields.io/badge/Agent-SKILL.md-6741A5)](SKILL.md)

~~~text
Source Mac            SSH             Agent host
clipboard / PNG  ──────────────►  /tmp/<uuid>.png
                                      │
                                      └── JSON · path + SHA-256 + bytes
~~~

## Quick start

Use Python 3.10+ and Bash or Zsh. The Python scripts use only the standard library.

~~~sh
git clone https://github.com/GitZhangChi/agent-image-bridge.git
cd agent-image-bridge
~~~

With a screenshot in the current directory, run the local path first. This command does not contact another machine or read the clipboard.

~~~sh
python3 scripts/image-bridge.py ./screenshot.png
~~~

The returned `path` belongs to `host`. Here is a sample response for the 1×1 pixel below, with the host and filename replaced.

~~~json
{
  "host": "studio",
  "path": "/tmp/example.png",
  "sha256": "431ced6916a2a21a156e38701afe55bbd7f88969fbbfc56d7fe099d47f265460",
  "bytes": 68
}
~~~

<details>
<summary>Try it without a screenshot or SSH access</summary>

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

## Choose the source and destination

Replace `studio` with a trusted SSH alias configured in `~/.ssh/config`. Verify host identity and noninteractive login first. A host alias goes after `--from` or `--to`. Configure the username and port in SSH.

| Task | Command from this checkout |
| --- | --- |
| Read this Mac’s clipboard once | `python3 scripts/image-bridge.py --clipboard` |
| Pull a named file | `python3 scripts/image-bridge.py --from studio /tmp/chart.png` |
| Pull a Mac clipboard image | `python3 scripts/image-bridge.py --from studio --clipboard` |
| Push a local image | `python3 scripts/image-bridge.py --to studio ./chart.png` |

**Remote clipboard setup.** Clone the repository into `~/agent-image-bridge` on the source Mac. Its SSH session must have Python, Swift and access to the desired pasteboard. If installed elsewhere, set `BRIDGE_REMOTE_SCRIPT` on the calling machine to the absolute remote path of `scripts/image-bridge.py`.

## Offline OCR on macOS

~~~sh
swift scripts/macos-ocr.swift ./screenshot.png
swift scripts/macos-ocr.swift --json ./screenshot.png
~~~

Install the macOS developer tools for Swift. The [Vision helper](scripts/macos-ocr.swift) requests Simplified Chinese, Traditional Chinese and English. JSON contains image dimensions, lines and character boxes. Each `[x,y,width,height]` uses pixels from the top left. Boxes can overlap or be missing. Check redactions visually.

## Troubleshooting and privacy

- **SSH unavailable.** Test `ssh -o BatchMode=yes studio true`. Pushes also require `/usr/bin/shasum` at the destination.
- **Invalid PNG.** The bridge checks PNG framing and chunk CRCs. Use PNG on Linux. macOS can convert some other formats with `sips`.
- **File lifetime.** A remote clipboard read leaves copies in `/tmp` on both machines. Only transfer an authorized image. Remove the specific copies when finished.

## Use as an agent skill

For agents that read [SKILL.md](SKILL.md), install the whole repository. This example uses the user skills directory. If you already cloned the project, you can link that folder instead. Keep `scripts/` alongside the skill.

~~~sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/GitZhangChi/agent-image-bridge.git "$HOME/.agents/skills/agent-image-bridge"
~~~

> Pull only `/tmp/chart.png` from my SSH alias `studio`. Give me its local path and checksum. Leave the clipboard alone.

## Tests and feedback

~~~sh
python3 scripts/test-image-bridge.py
~~~

[Open an issue](https://github.com/GitZhangChi/agent-image-bridge/issues/new) with your OS, Python version and the transfer direction and a sanitized error message. Remove private data first.

If this saved you time, a GitHub star helps others find the project. · [MIT](LICENSE) © GitZhangChi
