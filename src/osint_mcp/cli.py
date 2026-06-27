"""CLI entry point: osint-mcp install | config | status | serve."""

from __future__ import annotations

import sys

import click
from rich.console import Console
from rich.table import Table

console = Console()


@click.group(invoke_without_command=True)
@click.version_option(package_name="osint-mcp")
@click.pass_context
def main(ctx: click.Context):
    """osint-mcp — free OSINT tools as MCP tools for AI agents.

    Running with no subcommand starts the MCP server (stdio transport).
    This is what Claude Desktop and uvx osint-mcp use.
    """
    if ctx.invoked_subcommand is None:
        ctx.invoke(serve)


# ---------------------------------------------------------------------------
# serve
# ---------------------------------------------------------------------------

@main.command()
@click.option("--no-auto-install", is_flag=True, default=False,
              help="Skip the automatic first-run tool installation.")
def serve(no_auto_install: bool = False):
    """Start the MCP server (stdio transport) for use with Claude Desktop etc."""
    from osint_mcp.server import serve as _serve

    _serve(skip_bootstrap=no_auto_install)


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------

@main.command()
def status():
    """Show which OSINT tools are installed on this machine."""
    from osint_mcp.tools.registry import get_all_tools

    tools = get_all_tools()
    table = Table(title="osint-mcp tool status", show_lines=True)
    table.add_column("MCP Tool", style="cyan", no_wrap=True)
    table.add_column("Binary", style="yellow")
    table.add_column("Status", style="bold")

    for tool in tools:
        binary = tool.BINARY or "—"
        if tool.is_available():
            status_str = "[green]✓ available[/green]"
        else:
            status_str = "[red]✗ not installed[/red]"
        table.add_row(tool.name, binary, status_str)

    console.print(table)
    total = len(tools)
    available = sum(1 for t in tools if t.is_available())
    console.print(f"\n[bold]{available}/{total}[/bold] tools available.")
    if available < total:
        console.print("Run [bold cyan]osint-mcp install[/bold cyan] to install missing tools.")


# ---------------------------------------------------------------------------
# install
# ---------------------------------------------------------------------------

@main.command()
@click.option("--category", default=None, help="Install tools in a specific category only.")
@click.option("--dry-run", is_flag=True, help="Print commands that would run without executing.")
def install(category: str | None, dry_run: bool):
    """Install OSINT tools for this machine (macOS/Linux auto-detected)."""
    from osint_mcp.installer.detect import get_installer
    from osint_mcp.tools.registry import get_all_tools

    installer = get_installer()
    if installer is None:
        console.print("[bold red]Unsupported platform. Only macOS and Linux are supported.[/bold red]")
        sys.exit(1)

    tools = get_all_tools()
    missing = [t for t in tools if t.BINARY and not t.is_available()]

    if category:
        # Filter by module path segment
        missing = [
            t for t in missing
            if category.lower() in type(t).__module__
        ]

    if not missing:
        console.print("[bold green]All tools are already installed![/bold green]")
        return

    console.print(f"[bold]Installing {len(missing)} missing tool(s)…[/bold]\n")
    for tool in missing:
        console.print(f"[cyan]→ {tool.name}[/cyan] (binary: {tool.BINARY})")
        installer.install_tool(tool, dry_run=dry_run)

    console.print("\n[bold green]Done![/bold green] Run [cyan]osint-mcp status[/cyan] to verify.")


# ---------------------------------------------------------------------------
# config
# ---------------------------------------------------------------------------

@main.group()
def config():
    """Manage API keys and settings."""


@config.command("set")
@click.argument("assignment")  # key=value
def config_set(assignment: str):
    """Set a config value. Usage: osint-mcp config set shodan_key=abc123"""
    if "=" not in assignment:
        console.print("[red]Usage: osint-mcp config set KEY=VALUE[/red]")
        sys.exit(1)
    key, _, value = assignment.partition("=")
    from osint_mcp import config as cfg

    cfg.set_value(key.strip(), value.strip())
    console.print(f"[green]Saved[/green] {key.strip()} → {value.strip()[:4]}****")


@config.command("get")
@click.argument("key")
def config_get(key: str):
    """Get a config value."""
    from osint_mcp import config as cfg

    val = cfg.get(key)
    if val:
        masked = val[:4] + "****" if len(val) > 4 else "****"
        console.print(f"{key} = {masked}")
    else:
        console.print(f"[yellow]{key}[/yellow] is not set.")


@config.command("list")
def config_list():
    """List all stored config keys."""
    from osint_mcp import config as cfg

    data = cfg.all_keys()
    if not data:
        console.print("[yellow]No config values stored.[/yellow]")
        return
    table = Table(title="Stored config keys")
    table.add_column("Key", style="cyan")
    table.add_column("Value (masked)")
    for k, v in data.items():
        masked = v[:4] + "****" if len(v) > 4 else "****"
        table.add_row(k, masked)
    console.print(table)


@config.command("delete")
@click.argument("key")
def config_delete(key: str):
    """Delete a config key."""
    from osint_mcp import config as cfg

    if cfg.delete(key):
        console.print(f"[green]Deleted[/green] {key}")
    else:
        console.print(f"[yellow]{key}[/yellow] was not set.")
