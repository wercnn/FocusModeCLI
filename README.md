# FocusMode CLI

A macOS CLI tool that launches saved app sets, hides your current apps, and tracks session time.

```
mode record study    # save open apps as a mode
mode load study      # hide current apps, open study apps
mode exit            # restore everything, log session
mode stats           # see time spent per mode
```

---

## Install

Requires Python 3.11+ and [pipx](https://pipx.pypa.io).

```bash
pipx install git+https://github.com/wercnn/FocusModeCLI
```

Or clone and install locally:

```bash
git clone https://github.com/wercnn/FocusModeCLI
cd FocusModeCLI
pipx install .
```

### Permissions

On first run, FocusMode needs Accessibility access to manage your apps.

Go to **System Settings → Privacy & Security → Accessibility** and add your terminal (Terminal, iTerm2, Warp, etc.).

---

## Commands

| Command | What it does |
|---|---|
| `mode record <name>` | Save currently open apps as a named mode |
| `mode load <name>` | Hide current apps, open the mode's apps |
| `mode exit` | Restore previously hidden apps, log session end |
| `mode list` | List all saved modes |
| `mode delete <name>` | Delete a saved mode |
| `mode stats` | Show time spent per mode (today + this week) |
| `mode status` | Show active mode and elapsed time |
| `mode reset` | Clear state without restoring apps (escape hatch) |

---

## How it works

**Recording** snapshots your currently open apps by name.

**Loading** a mode:
1. Hides every app not in the mode
2. Shows or launches the mode's apps (no duplicate Dock entries)
3. Writes a recovery snapshot to `~/.focusmode/state.json` before touching anything

**Exiting** a mode restores only apps that were visible before — apps that were already hidden stay hidden.

**Session time** is logged to `~/.focusmode/sessions.jsonl` on every load and exit.

---

## Data

Everything lives in `~/.focusmode/`:

```
~/.focusmode/
├── modes.json       # saved modes
├── state.json       # active session (cleared on exit)
└── sessions.jsonl   # append-only session log
```

---

## Debug mode

```bash
FOCUSMODE_DEBUG=1 mode load study
```

Prints every AppleScript call and result.

---

## Roadmap

**v1.1** — Window positioning, Chrome tab restore, VS Code project restore, `mode edit` TUI

**v1.2** — Distraction blocker, `mode doctor`, `mode export` / `mode import`
