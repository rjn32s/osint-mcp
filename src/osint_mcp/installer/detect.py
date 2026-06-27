"""Detect OS / architecture / available package managers."""

from __future__ import annotations

import platform
import shutil
import sys


def os_name() -> str:
    return sys.platform  # "darwin", "linux", "win32"


def is_macos() -> bool:
    return sys.platform == "darwin"


def is_linux() -> bool:
    return sys.platform.startswith("linux")


def arch() -> str:
    return platform.machine().lower()  # "x86_64", "arm64", "aarch64"


def has_brew() -> bool:
    return shutil.which("brew") is not None


def has_apt() -> bool:
    return shutil.which("apt-get") is not None


def has_yum() -> bool:
    return shutil.which("yum") is not None or shutil.which("dnf") is not None


def has_go() -> bool:
    return shutil.which("go") is not None


def get_installer():
    """Return the right Installer instance for the current OS, or None."""
    if is_macos():
        from osint_mcp.installer.macos import MacOSInstaller
        return MacOSInstaller()
    if is_linux():
        from osint_mcp.installer.linux import LinuxInstaller
        return LinuxInstaller()
    return None
