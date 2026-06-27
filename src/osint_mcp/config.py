"""Config management: reads/writes ~/.osint-mcp/config.json."""

from __future__ import annotations

import json
import os
from pathlib import Path


CONFIG_DIR = Path.home() / ".osint-mcp"
CONFIG_FILE = CONFIG_DIR / "config.json"


def _load() -> dict:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def _save(data: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(data, indent=2))


def get(key: str) -> str | None:
    """Return a config value, falling back to an environment variable of the same name uppercased."""
    env_val = os.environ.get(key.upper())
    if env_val:
        return env_val
    return _load().get(key)


def set_value(key: str, value: str) -> None:
    data = _load()
    data[key] = value
    _save(data)


def delete(key: str) -> bool:
    data = _load()
    if key in data:
        del data[key]
        _save(data)
        return True
    return False


def all_keys() -> dict:
    return _load()
