import subprocess
import logging

logger = logging.getLogger("focusmode")


class ASResult:
    def __init__(self, success: bool, value: str = "", error: str = ""):
        self.success = success
        self.value = value
        self.error = error

    def __bool__(self):
        return self.success


def run_applescript(script: str) -> ASResult:
    """Run an AppleScript string. Never raises. Always returns ASResult."""
    logger.debug(f"AppleScript -> {script[:120].strip()}...")
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode != 0:
            logger.warning(f"AppleScript failed: {result.stderr.strip()}")
            return ASResult(success=False, error=result.stderr.strip())
        return ASResult(success=True, value=result.stdout.strip())
    except subprocess.TimeoutExpired:
        logger.error("AppleScript timed out after 10s")
        return ASResult(success=False, error="timeout")
    except Exception as e:
        logger.error(f"AppleScript unexpected error: {e}")
        return ASResult(success=False, error=str(e))


def check_accessibility() -> bool:
    result = run_applescript(
        'tell application "System Events" to get name of first process'
    )
    return result.success


def get_running_apps() -> list[dict]:
    # Build a tab-delimited string per process to avoid comma ambiguity in paths.
    result = run_applescript("""
        tell application "System Events"
            set procs to every process where background only is false
            set output to ""
            set LF to (ASCII character 10)
            repeat with p in procs
                set pName to name of p
                set pVisible to visible of p
                try
                    set pFile to POSIX path of (file of p as alias)
                on error
                    set pFile to ""
                end try
                set output to output & pName & tab & (pVisible as string) & tab & pFile & LF
            end repeat
            return output
        end tell
    """)

    if not result:
        logger.warning("Could not get running apps - returning empty list")
        return []

    import os.path
    ALWAYS_IGNORE = {"SystemUIServer", "Dock", "NotificationCenter", "ControlCenter"}

    apps = []
    for line in result.value.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        name = parts[0].strip()
        was_visible = parts[1].strip().lower() == "true"
        file_path = parts[2].strip() if len(parts) > 2 else ""

        # Derive the bundle name from the .app path so open -a works correctly.
        # e.g. /Applications/Visual Studio Code.app -> "Visual Studio Code"
        if file_path.endswith(".app"):
            launch_name = os.path.splitext(os.path.basename(file_path))[0]
        else:
            launch_name = name

        if name not in ALWAYS_IGNORE:
            apps.append({"name": name, "launch_name": launch_name, "was_visible": was_visible})

    return apps


def hide_app(app_name: str) -> ASResult:
    script = f"""
        tell application "System Events"
            if exists process "{app_name}" then
                set visible of process "{app_name}" to false
            end if
        end tell
    """
    result = run_applescript(script)
    if not result:
        logger.warning(f"Could not hide '{app_name}': {result.error}")
    return result


def show_app(app_name: str) -> ASResult:
    script = f"""
        tell application "System Events"
            if exists process "{app_name}" then
                set visible of process "{app_name}" to true
            end if
        end tell
    """
    result = run_applescript(script)
    if not result:
        logger.warning(f"Could not show '{app_name}': {result.error}")
    return result


def launch_app(app_name: str) -> ASResult:
    """Use 'open -a' - more reliable than AppleScript for launching."""
    try:
        result = subprocess.run(
            ["open", "-a", app_name],
            capture_output=True,
            text=True,
            timeout=15
        )
        if result.returncode != 0:
            logger.warning(f"Could not launch '{app_name}': {result.stderr.strip()}")
            return ASResult(success=False, error=result.stderr.strip())
        return ASResult(success=True)
    except Exception as e:
        logger.error(f"Launch failed for '{app_name}': {e}")
        return ASResult(success=False, error=str(e))
