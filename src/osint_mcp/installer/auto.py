"""Auto-bootstrap: install missing OSINT tools on first server start.

All output goes to stderr so the MCP stdio protocol (stdout) is not polluted.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from rich.console import Console

# Marker created after a successful bootstrap so we skip on subsequent runs.
_MARKER = Path.home() / ".osint-mcp" / ".bootstrapped"

# Common paths that may not be in PATH when Claude Desktop launches the subprocess.
# sys.executable's parent is the active venv/bin — pip-installed scripts land there.
_EXTRA_PATHS = [
    str(Path(sys.executable).parent),   # venv bin (holehe, maigret, dnsrecon…)
    str(Path.home() / "go" / "bin"),
    "/opt/homebrew/bin",
    "/opt/homebrew/sbin",
    "/usr/local/bin",
    "/usr/local/go/bin",
    str(Path.home() / ".local" / "bin"),
    str(Path.home() / ".cargo" / "bin"),
]


def ensure_extended_path() -> None:
    """Prepend venv/bin, Go/brew/local paths to os.environ['PATH'] if missing."""
    current_paths = os.environ.get("PATH", "").split(os.pathsep)
    additions = [p for p in _EXTRA_PATHS if p not in current_paths and Path(p).is_dir()]
    if additions:
        os.environ["PATH"] = os.pathsep.join(additions + current_paths)


def bootstrap_tools(force: bool = False) -> None:
    """Install all missing OSINT tools. Safe to call on every server start —
    skips silently after the first successful run unless *force* is True.
    All output is written to stderr.
    """
    if not force and _MARKER.exists():
        # Already bootstrapped; just make sure PATH is extended.
        ensure_extended_path()
        return

    ensure_extended_path()

    from osint_mcp.installer.detect import get_installer
    from osint_mcp.tools.registry import get_all_tools

    err = Console(stderr=True, highlight=False)
    installer = get_installer()

    if installer is None:
        err.print(
            "[yellow][osint-mcp][/yellow] Auto-install skipped: "
            "unsupported platform (only macOS and Linux supported)."
        )
        return

    tools = get_all_tools()
    missing = [t for t in tools if t.BINARY and not t.is_available()]

    if not missing:
        _MARKER.parent.mkdir(parents=True, exist_ok=True)
        _MARKER.touch()
        return

    err.print(
        f"[bold cyan][osint-mcp][/bold cyan] First run — installing "
        f"{len(missing)} OSINT tool(s) in the background…"
    )
    err.print("[dim]Output below goes to stderr and won't affect the MCP protocol.[/dim]\n")

    failed: list[str] = []
    for tool in missing:
        err.print(f"  [cyan]→[/cyan] {tool.name} ({tool.BINARY})")
        ok = installer.install_tool(tool, dry_run=False, err_console=err)
        if not ok:
            failed.append(tool.name)

    if failed:
        err.print(
            f"\n[yellow][osint-mcp][/yellow] {len(failed)} tool(s) could not be installed "
            f"automatically: {', '.join(failed)}"
        )
        err.print(
            "[dim]Run [bold]osint-mcp install[/bold] manually to retry, "
            "or run [bold]osint-mcp status[/bold] to see what is missing.[/dim]"
        )
    else:
        err.print("\n[bold green][osint-mcp][/bold green] All tools installed successfully!")

    # Mark bootstrap done even if some failed — partial installs are fine.
    _MARKER.parent.mkdir(parents=True, exist_ok=True)
    _MARKER.touch()
