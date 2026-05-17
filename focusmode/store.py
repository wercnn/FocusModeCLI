import json
from pathlib import Path

BASE_DIR = Path.home() / ".focusmode"
MODES_FILE = BASE_DIR / "modes.json"
STATE_FILE = BASE_DIR / "state.json"


def ensure_dirs():
    BASE_DIR.mkdir(exist_ok=True)
    if not MODES_FILE.exists():
        MODES_FILE.write_text("{}")
    if not STATE_FILE.exists():
        STATE_FILE.write_text("{}")


def read_modes() -> dict:
    try:
        return json.loads(MODES_FILE.read_text())
    except (json.JSONDecodeError, FileNotFoundError):
        return {}


def write_modes(modes: dict):
    MODES_FILE.write_text(json.dumps(modes, indent=2))


_corruption_warned = False


def read_state() -> dict:
    global _corruption_warned
    try:
        return json.loads(STATE_FILE.read_text())
    except json.JSONDecodeError:
        if not _corruption_warned:
            print("⚠   state.json is corrupted. Run 'mode reset' to clear it.")
            _corruption_warned = True
        return {}
    except FileNotFoundError:
        return {}


def write_state(state: dict):
    STATE_FILE.write_text(json.dumps(state, indent=2))


def clear_state():
    STATE_FILE.write_text("{}")
