import os
import logging
import click
from datetime import datetime, timezone

from focusmode.store import ensure_dirs, read_modes, write_modes, read_state, clear_state
from focusmode.applescript import check_accessibility
from focusmode.loader import load_mode, exit_mode
from focusmode.timer import print_stats

if os.environ.get("FOCUSMODE_DEBUG"):
    logging.basicConfig(level=logging.DEBUG, format="%(levelname)s  %(message)s")
else:
    logging.basicConfig(level=logging.WARNING)


def require_accessibility():
    if not check_accessibility():
        click.echo("⚠   FocusMode needs Accessibility access to manage your apps.\n")
        click.echo("   Go to: System Settings → Privacy & Security → Accessibility")
        click.echo("   Add your terminal app (Terminal / iTerm2 / Warp) to the list.\n")
        raise SystemExit(1)


def warn_if_stale(state: dict):
    if not state.get("active_mode") or not state.get("started_at"):
        return
    started_at = datetime.fromisoformat(state["started_at"])
    elapsed = datetime.now(timezone.utc) - started_at
    if elapsed.total_seconds() > 12 * 3600:
        hours = int(elapsed.total_seconds() // 3600)
        click.echo(f"⚠   Session '{state['active_mode']}' has been active for {hours}h — may be stale.")
        click.echo("   Run 'mode exit' to end it or 'mode reset' to clear state.\n")


@click.group()
def cli():
    ensure_dirs()
    warn_if_stale(read_state())


@cli.command()
@click.argument("name")
def record(name):
    """Save currently open apps as a mode."""
    require_accessibility()
    from focusmode.applescript import get_running_apps
    apps = get_running_apps()
    if not apps:
        click.echo("⚠   No apps detected. Check Accessibility permissions.")
        return
    app_names = [a["launch_name"] for a in apps]
    modes = read_modes()
    modes[name] = {"apps": app_names}
    write_modes(modes)
    click.echo(f"✓  Saved '{name}' with {len(app_names)} apps: {', '.join(app_names)}")


@cli.command()
@click.argument("name")
def load(name):
    """Hide current apps and open a saved mode."""
    require_accessibility()
    modes = read_modes()
    if name not in modes:
        click.echo(f"✗  Mode '{name}' not found. Run 'mode list' to see saved modes.")
        return
    load_mode(name, modes[name])


@cli.command("exit")
def exit_cmd():
    """Restore previous apps and end the current mode."""
    require_accessibility()
    exit_mode()


@cli.command("list")
def list_cmd():
    """List all saved modes."""
    modes = read_modes()
    if not modes:
        click.echo("No modes saved yet. Run 'mode record <name>' to create one.")
        return
    state = read_state()
    active = state.get("active_mode")
    for name, config in modes.items():
        apps = ", ".join(config.get("apps", []))
        marker = " ← active" if name == active else ""
        click.echo(f"  {name}{marker}")
        click.echo(f"    {apps}\n")


@cli.command()
@click.argument("name")
def delete(name):
    """Delete a saved mode."""
    state = read_state()
    if state.get("active_mode") == name:
        click.echo(f"⚠   '{name}' is currently active. Run 'mode exit' first.")
        return
    modes = read_modes()
    if name not in modes:
        click.echo(f"✗  Mode '{name}' not found.")
        return
    del modes[name]
    write_modes(modes)
    click.echo(f"✓  Deleted '{name}'")


@cli.command()
def stats():
    """Show time spent per mode."""
    print_stats()


@cli.command()
def status():
    """Show the active mode and how long you've been in it."""
    state = read_state()
    if not state.get("active_mode"):
        click.echo("No active mode.")
        return
    mode = state["active_mode"]
    started_at = datetime.fromisoformat(state["started_at"])
    elapsed = datetime.now(timezone.utc) - started_at
    hours, rem = divmod(int(elapsed.total_seconds()), 3600)
    minutes = rem // 60
    click.echo(f"◉ {mode}  —  {hours}h {minutes:02d}m")


@cli.command()
def reset():
    """Nuclear reset — clears state without restoring anything."""
    state = read_state()
    if not state.get("active_mode"):
        click.echo("No active state to reset.")
        return
    click.echo(f"⚠   This will clear the active '{state['active_mode']}' session.")
    click.echo("   Your apps will NOT be restored automatically.")
    if click.confirm("   Continue?"):
        clear_state()
        click.echo("✓  State cleared. You may need to reopen your apps manually.")


if __name__ == "__main__":
    cli()
