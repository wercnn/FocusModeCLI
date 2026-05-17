import json
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

SESSION_LOG = Path.home() / ".focusmode" / "sessions.jsonl"
logger = __import__("logging").getLogger("focusmode")


def log_session_start(mode_name: str):
    entry = {
        "event": "start",
        "mode": mode_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    with open(SESSION_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


def log_session_end(mode_name: str, started_at: datetime):
    now = datetime.now(timezone.utc)
    duration = int((now - started_at).total_seconds())
    entry = {
        "event": "end",
        "mode": mode_name,
        "timestamp": now.isoformat(),
        "duration_seconds": duration,
    }
    with open(SESSION_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")


def close_orphan_session():
    if not SESSION_LOG.exists():
        return

    lines = SESSION_LOG.read_text().splitlines()
    entries = []
    for line in lines:
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    if not entries:
        return

    last = entries[-1]
    if last.get("event") == "start":
        started_at = datetime.fromisoformat(last["timestamp"])
        logger.warning(f"Orphan session found for '{last['mode']}' - closing it")
        log_session_end(last["mode"], started_at)


def get_stats() -> dict:
    if not SESSION_LOG.exists():
        return {"today": {}, "week": {}}

    now = datetime.now(timezone.utc)
    today = now.date()
    week_start = today - timedelta(days=today.weekday())

    today_totals: dict = defaultdict(int)
    week_totals: dict = defaultdict(int)

    for line in SESSION_LOG.read_text().splitlines():
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if entry.get("event") != "end":
            continue
        mode = entry["mode"]
        duration = entry.get("duration_seconds", 0)
        ts = datetime.fromisoformat(entry["timestamp"]).date()
        if ts == today:
            today_totals[mode] += duration
        if ts >= week_start:
            week_totals[mode] += duration

    return {"today": dict(today_totals), "week": dict(week_totals)}


def format_duration(seconds: int) -> str:
    h = seconds // 3600
    m = (seconds % 3600) // 60
    return f"{h}h {m:02d}m"


def render_bar(value: int, max_value: int, width: int = 15) -> str:
    if max_value == 0:
        return "░" * width
    filled = round((value / max_value) * width)
    return "█" * filled + "░" * (width - filled)


def print_stats():
    stats = get_stats()
    if not stats["week"] and not stats["today"]:
        print("No sessions logged yet. Run 'mode load <name>' to start.")
        return

    for period, label in [("week", "This week"), ("today", "Today")]:
        totals = stats[period]
        if not totals:
            continue
        max_val = max(totals.values()) if totals else 1
        print(f"\n{label}")
        print("─" * 42)
        for mode, seconds in sorted(totals.items(), key=lambda x: -x[1]):
            bar = render_bar(seconds, max_val)
            duration = format_duration(seconds)
            print(f"  {mode:<12} {bar}  {duration}")
