"""Base class for all OSINT tools."""

from __future__ import annotations

import os
import shutil
import sys
from abc import ABC, abstractmethod
from pathlib import Path

# Common paths not always in PATH when a subprocess is launched by Claude Desktop.
# sys.executable's parent is the venv bin — pip-installed scripts (holehe, maigret…) land there.
_EXTRA_PATHS = [
    str(Path(sys.executable).parent),   # venv/bin — covers pip-installed CLI tools
    str(Path.home() / "go" / "bin"),
    "/opt/homebrew/bin",
    "/opt/homebrew/sbin",
    "/usr/local/bin",
    "/usr/local/go/bin",
    str(Path.home() / ".local" / "bin"),
]


def _which(binary: str) -> str | None:
    """shutil.which() extended to check common Go/brew install locations."""
    result = shutil.which(binary)
    if result:
        return result
    for directory in _EXTRA_PATHS:
        candidate = Path(directory) / binary
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


class BaseTool(ABC):
    name: str
    description: str
    input_schema: dict

    # Set to the binary name if the tool requires an external binary on PATH.
    BINARY: str | None = None

    # Set to the config key name for an optional API key (e.g. "shodan_key").
    REQUIRES_KEY: str | None = None

    # Install directives used by the installer subsystem.
    INSTALL_MACOS: list[str] = []
    INSTALL_LINUX: list[str] = []
    INSTALL_LINUX_APT: list[str] = []
    INSTALL_LINUX_YUM: list[str] = []
    # Go module path, e.g. "github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest"
    INSTALL_GO_PKG: str | None = None
    # pip package name, e.g. "theHarvester"
    INSTALL_PIP: str | None = None

    def is_available(self) -> bool:
        if self.BINARY:
            return _which(self.BINARY) is not None
        return True

    def unavailable_message(self) -> str:
        lines = [f"Tool `{self.name}` is not available: binary `{self.BINARY}` not found on PATH."]
        lines.append("Run `osint-mcp install` to install all OSINT tools, or install manually:")
        if self.INSTALL_MACOS:
            lines.append(f"  macOS:  {'; '.join(self.INSTALL_MACOS)}")
        if self.INSTALL_LINUX_APT:
            lines.append(f"  Linux:  {'; '.join(self.INSTALL_LINUX_APT)}")
        if self.INSTALL_GO_PKG:
            lines.append(f"  Go:     go install {self.INSTALL_GO_PKG}")
        if self.INSTALL_PIP:
            lines.append(f"  pip:    pip install {self.INSTALL_PIP}")
        return "\n".join(lines)

    @abstractmethod
    async def run(self, args: dict) -> str: ...

    async def __call__(self, args: dict) -> str:
        if self.BINARY and not self.is_available():
            return self.unavailable_message()
        return await self.run(args)
