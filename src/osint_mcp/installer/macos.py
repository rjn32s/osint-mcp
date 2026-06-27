"""macOS installer — Homebrew + go install + pip/uv."""

from __future__ import annotations

import shutil
import sys

from osint_mcp.installer.base import BaseInstaller
from osint_mcp.installer.detect import has_go


def _pip_cmd(package: str) -> list[str]:
    """Use `uv pip install` when available (uv venvs don't ship pip by default)."""
    if shutil.which("uv"):
        return ["uv", "pip", "install", "--python", sys.executable, "--upgrade", package]
    return [sys.executable, "-m", "pip", "install", "--upgrade", package]


class MacOSInstaller(BaseInstaller):
    def _install_commands(self, tool) -> list[list[str]]:
        commands: list[list[str]] = []

        if tool.INSTALL_MACOS:
            for cmd_str in tool.INSTALL_MACOS:
                commands.append(cmd_str.split())

        elif tool.INSTALL_GO_PKG and has_go():
            commands.append(["go", "install", "-v", tool.INSTALL_GO_PKG])

        elif tool.INSTALL_PIP:
            commands.append(_pip_cmd(tool.INSTALL_PIP))

        return commands
