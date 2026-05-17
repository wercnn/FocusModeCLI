import time
from datetime import datetime, timezone

from focusmode.applescript import get_running_apps, hide_app, show_app, launch_app
from focusmode.store import write_state, clear_state, read_state
from focusmode.timer import log_session_start, log_session_end, close_orphan_session

APP_LAUNCH_DELAY = 0.3


def load_mode(mode_name: str, mode_config: dict):
    state = read_state()

    if state.get("active_mode"):
        print(f"⚠   '{state['active_mode']}' is already active. Run 'mode exit' first.")
        return

    close_orphan_session()

    current_apps = get_running_apps()
    mode_app_names = set(mode_config["apps"])

    # launch_name -> process name for currently running apps
    running = {a["launch_name"]: a["name"] for a in current_apps}

    # Only hide apps that aren't part of the mode being loaded
    apps_to_hide = [a for a in current_apps if a["launch_name"] not in mode_app_names]

    write_state({
        "active_mode": mode_name,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "hidden_apps": [{"name": a["name"], "was_visible": a["was_visible"]} for a in apps_to_hide],
    })

    print("Hiding current apps...")
    for app in apps_to_hide:
        if not app["was_visible"]:
            continue
        result = hide_app(app["name"])
        status = "✓" if result else "✗"
        print(f"  {status} {app['name']}")

    print(f"\nOpening {mode_name} apps...")
    failed = []
    for app_name in mode_config["apps"]:
        if app_name in running:
            # Already running — just unhide it, don't launch a second instance
            result = show_app(running[app_name])
        else:
            result = launch_app(app_name)
            time.sleep(APP_LAUNCH_DELAY)
        status = "✓" if result else "✗"
        print(f"  {status} {app_name}")
        if not result:
            failed.append(app_name)

    log_session_start(mode_name)

    if failed:
        print(f"\n⚠   Could not open: {', '.join(failed)}")
        print(f"   Check app names with: mode list")
    else:
        print(f"\n✓  {mode_name} loaded")


def exit_mode():
    state = read_state()

    if not state.get("active_mode"):
        print("No active mode. Nothing to exit.")
        return

    mode_name = state["active_mode"]
    started_at = datetime.fromisoformat(state["started_at"])
    hidden_apps = state.get("hidden_apps", [])

    log_session_end(mode_name, started_at)

    print("Restoring your previous apps...")
    for app in hidden_apps:
        if not app["was_visible"]:
            continue
        result = show_app(app["name"])
        status = "✓" if result else "✗"
        print(f"  {status} {app['name']}")

    clear_state()
    print(f"\n✓  Exited {mode_name}")
