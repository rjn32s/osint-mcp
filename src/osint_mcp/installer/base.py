"""Base installer ABC."""

from __future__ import annotations

import subprocess
from abc import ABC, abstractmethod

from rich.console import Console

_default_console = Console()
_stderr_console = Console(stderr=True, highlight=False)


class BaseInstaller(ABC):
    @abstractmethod
    def _install_commands(self, tool) -> list[list[str]]:
        """Return a list of shell-command argument lists for installing *tool*."""
        ...

    def install_tool(
        self,
        tool,
        dry_run: bool = False,
        err_console: Console | None = None,
    ) -> bool:
        """Run installation commands for a tool. Returns True on success.

        *err_console* — if provided, all output goes there (use a stderr Console
        when bootstrapping from the MCP server so stdout stays clean for the protocol).
        """
        from osint_mcp.installer.detect import has_go

        out = err_console or _default_console

        commands = self._install_commands(tool)

        if tool.INSTALL_GO_PKG and not has_go() and not commands:
            out.print(
                f"    [yellow]⚠[/yellow] Go not found — skipping [bold]{tool.name}[/bold]. "
                "Install Go from https://go.dev/dl/ then re-run."
            )
            return False

        if not commands:
            out.print(
                f"    [yellow]⚠[/yellow] No install recipe for [bold]{tool.name}[/bold] on this platform."
            )
            return False

        for cmd in commands:
            cmd_str = " ".join(cmd)
            if dry_run:
                out.print(f"    [dim]DRY RUN:[/dim] {cmd_str}")
                continue
            out.print(f"    [dim]$ {cmd_str}[/dim]")
            result = subprocess.run(cmd, capture_output=False)
            if result.returncode != 0:
                out.print(f"    [red]✗[/red] Command failed (exit {result.returncode})")
                return False

        if not dry_run:
            out.print(f"    [green]✓[/green] Installed {tool.name}")
        return True
