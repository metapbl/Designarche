<p align="center">
  <strong>Language:</strong>
  <a href="README.md">English</a> |
  <a href="README.ko.md">한국어</a> |
  <a href="README.zh-CN.md">简体中文</a> |
  <a href="README.ja.md">日本語</a> |
  <a href="README.es.md">Español</a> |
  <a href="README.ru.md">Русский</a>
</p>

# Designarche

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue?style=flat-square"></a>
  <a href="https://agentskills.io/specification"><img alt="Agent Skills" src="https://img.shields.io/badge/Agent_Skills-format-6f42c1?style=flat-square"></a>
  <a href="#status"><img alt="Platform: Windows, macOS, Linux" src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-0078D4?style=flat-square"></a>
  <a href="#the-pyside6-theme"><img alt="Theme: Python 3.10+, PySide6 6.8+" src="https://img.shields.io/badge/theme-Python_3.10%2B%20%7C%20PySide6_6.8%2B-3776AB?style=flat-square&logo=python&logoColor=white"></a>
</p>

An Agent Skill that keeps AI-built interfaces from looking generated, on web, desktop, mobile and terminal.

## What it does

Designarche is a skill for AI coding agents. When the agent builds a screen or touches an existing one, the skill makes it follow the platform the screen runs on and avoid the generic patterns that make AI-made interfaces easy to spot.

- **Build a new screen.** The agent asks you once what it cannot learn from the project, writes a short direction line in concrete words (no "clean, modern"), reads only the rules for your platform and builds to them.
- **Audit an existing screen.** The agent lists every finding with its location and a grade (`must-fix`, `should-fix`, `consider`), stops, and changes only what you approve.
- **Check the result.** Screenshots of each color mode, measured contrast (WCAG 4.5:1 and 3:1) and the platform's checklist. A screen passes when no `must-fix` is left; checks that could not run are reported, never assumed.
- **Rules for four platforms:** web, desktop (Windows, macOS, Linux; any toolkit), mobile (iOS, Android, Flutter, React Native) and terminal (CLI, TUI).
- **A ready theme for Python desktop apps:** Arche Light/Dark for PySide6, which takes its colors from the system and follows high contrast.

It works in any language or framework. The skill is plain Markdown plus small Python scripts, with no hooks and nothing that runs on its own.

## Install

The skill is the `designarche` folder. Copy it (or link it) to where your agent looks for skills.

```bash
git clone https://github.com/metapbl/Designarche.git
```

| Agent | Skill folder |
|---|---|
| Claude Code | `~/.claude/skills/designarche` |
| Codex | `~/.agents/skills/designarche` |
| Other agents that read Agent Skills | the agent's skills folder |

macOS and Linux:

```bash
mkdir -p ~/.claude/skills && cp -R Designarche/designarche ~/.claude/skills/
```

Windows (PowerShell):

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse -Force Designarche\designarche "$HOME\.claude\skills"
```

For Codex, use `~/.agents/skills` instead of `~/.claude/skills`. Start a new agent session afterwards; the skill list should show `designarche`.

## Usage

Ask in your own words; the agent picks the skill up from the request. For example:

- "Build a settings window for my PySide6 photo organizer."
- "Audit the trips page of this web app for AI slop."
- "Check this CLI's output for color and help-text problems."
- "Apply the Arche Light/Dark theme to this PySide6 app."

If you want the agent to skip its questions, say so up front ("just do it"); it will state what it assumed in its first line.

## Example: an audit of a real app

The skill audited the main window of [AVD](https://github.com/metapbl/AVD), a PySide6 video downloader, in Claude Code. It listed seven findings, stopped, and fixed them after the owner approved:

| Grade | Finding | Fix |
|---|---|---|
| `must-fix` | "Done" and warning text in the light theme at 3.23:1 and 4.29:1 | Text in the normal text color; green and amber only on the ✓ and ⚠ marks |
| `must-fix` | Empty-list hint at 3.3:1 | A darker secondary text color (4.8:1 or more) |
| `must-fix` | Font sizes fixed in px, which ignore the system text size | Sizes in pt, which follow display scaling. **Still open:** at 150% Windows text size the text does not grow. The rule was later narrowed, and this now counts as `should-fix` |
| `should-fix` | Symbols in front of button labels (+ ⚙ ⓘ 📂 ▶) | Plain labels |
| `should-fix` | Window size and position not remembered | Saved and restored |
| `consider` | Info line starting with "•" when the uploader is missing | The line starts with the duration |
| `consider` | Red hover on Clear list, Cancel and ✕ | The shared hover style |

After the fixes, the check took dark and light screenshots and measured contrast again; no `must-fix` was left in what it measured. It also reported that it had not tried the system text-size setting. Trying it by hand later showed the font-size finding was not solved, which is why the skill never reports a check it did not run as passed.

| Before | After |
|---|---|
| <img src="images/audit-avd-before.png" alt="AVD main window before the audit: symbols on the buttons, info lines starting with a dot, light green Done text"> | <img src="images/audit-avd-after.png" alt="AVD main window after the audit: plain button labels, the duration alone on the info line, Done in normal text after a green check mark"> |

## The PySide6 theme

Arche Light/Dark is a theme for PySide6 desktop apps and PyInstaller builds on Windows and macOS. It has no fixed colors: it reads them from the system at runtime, so it follows light and dark mode, the accent color and high-contrast themes, and keeps text at 4.5:1. It needs Python 3.10+ and PySide6 6.8+ (6.10+ to detect high contrast). The generator copies one theme file into your app; nothing else from this repository goes into the app.

The Arche Light/Dark widget gallery on Windows 11, light on the left and dark on the right.

| Light | Dark |
|---|---|
| <img src="images/gallery-light-v3.png" alt="Widget gallery in light mode with system colors: buttons by role, inputs, check boxes, a list, a table, sliders and the color names"> | <img src="images/gallery-dark-v3.png" alt="The same widget gallery in dark mode"> |

```bash
python designarche/scripts/generate.py <app root> --theme ui/theme.py
```

It prints the theme file path. If the file already exists, it stops; add `--force` to overwrite it.

```python
from PySide6.QtWidgets import QApplication
from ui import theme

app = QApplication([])
theme.apply_theme(app, "system")  # "system", "dark" or "light"
```

Color names, button roles, settings and PyInstaller steps are in [designarche/references/pyside6-theme.md](designarche/references/pyside6-theme.md).

For a Rust app, `--rust src/theme.rs` writes one pure Rust file instead (no OS calls, std only) whose `derive` gives the same colors from the system colors the app passes in, plus the sizes. The app paints its own controls; inputs and a table of which color goes where are in [designarche/references/rust-theme.md](designarche/references/rust-theme.md).

For a web app, site or browser extension, `--css public/arche.css --accent 0066ff` writes one CSS file of variables: colors for light, dark and high contrast, plus the sizes. Your accent color is adjusted where needed to stay readable. There is no framework and no rule for controls; how to connect the variables is in [designarche/references/web-theme.md](designarche/references/web-theme.md).

## Development

```bash
python -m venv venv
venv/bin/python -m pip install -r requirements-dev.txt   # Windows: venv\Scripts\python
venv/bin/python -m pytest -q
venv/bin/python -m ruff check .
venv/bin/python gallery.py dark
```

The tests cover the theme (contrast, icons, switching), the generator, the Rust theme (built and run with rustc, clippy and rustfmt when they are installed), the web theme's CSS, the contrast script, and the skill folder itself (it must work when copied alone and follow the Agent Skills format).

## Status

- Checked on Windows 11 with Claude Code, including audits of a PySide6 app and a web app.
- Codex reads the same Agent Skills format; installing in Codex has not been tried yet.
- CI runs the test suite on Windows, Linux and macOS (15 on Intel, 26 on Apple Silicon). Three PySide6 apps (theme 2.0.3) and one Rust app (theme 2.1.1) have also run on macOS 26 in an Intel virtual machine. The theme has not been checked on a physical Mac.
- The theme is version 2.2.0, for PySide6, Rust and the web. The web theme is in use on screens of one web app and two browser extensions. Its high-contrast colors were checked by emulation in Edge and Firefox, not yet with a real Windows contrast theme. A Flutter theme generator is planned.

## Help and contributing

Questions and bug reports go to the GitHub issues of this repository. When you report a problem with a rule or a slop sign, include the platform, the screen and what you expected.

Pull requests are welcome for rule fixes, new slop signs with a source, and translations. Keep each one to a single change, and run the tests and lint from [Development](#development) before you open it.

## Security

The skill installs no hooks and runs nothing by itself. Its scripts run only when the agent or you call them, write only inside the project folder you name (absolute paths and `..` are refused, existing files are kept unless you pass `--force`) and make no network connections.

To report a vulnerability, use **Report a vulnerability** on this repository's Security tab instead of a public issue.

## License

MIT. See [LICENSE](LICENSE). Ideas from other skills and guidelines are credited in [NOTICE](NOTICE).
