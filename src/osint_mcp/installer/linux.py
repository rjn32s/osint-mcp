"""Linux installer — apt/yum + go install + pip/uv."""

from __future__ import annotations

import shutil
import sys

from osint_mcp.installer.base import BaseInstaller
from osint_mcp.installer.detect import has_apt, has_go, has_yum


def _pip_cmd(package: str) -> list[str]:
    """Use `uv pip install` when available (uv venvs don't ship pip by default)."""
    if shutil.which("uv"):
        return ["uv", "pip", "install", "--python", sys.executable, "--upgrade", package]
    return [sys.executable, "-m", "pip", "install", "--upgrade", package]


class LinuxInstaller(BaseInstaller):
    def _install_commands(self, tool) -> list[list[str]]:
        commands: list[list[str]] = []

        if tool.INSTALL_LINUX_APT and has_apt():
            for cmd_str in tool.INSTALL_LINUX_APT:
                commands.append(cmd_str.split())

        elif tool.INSTALL_LINUX_YUM and has_yum():
            for cmd_str in tool.INSTALL_LINUX_YUM:
                commands.append(cmd_str.split())

        elif tool.INSTALL_LINUX:
            for cmd_str in tool.INSTALL_LINUX:
                commands.append(cmd_str.split())

        if tool.INSTALL_GO_PKG and has_go() and not commands:
            commands.append(["go", "install", "-v", tool.INSTALL_GO_PKG])

        elif tool.INSTALL_PIP and not commands:
            commands.append(_pip_cmd(tool.INSTALL_PIP))

        return commands
