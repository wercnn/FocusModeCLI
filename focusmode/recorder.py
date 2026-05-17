from focusmode.applescript import get_running_apps


def snapshot_apps() -> list[str]:
    apps = get_running_apps()
    return [a["name"] for a in apps]
