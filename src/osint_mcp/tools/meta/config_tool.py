"""MCP tool for reading and writing config values (API keys) from within an agent session."""

from __future__ import annotations

import json

from osint_mcp.tools.base import BaseTool
import osint_mcp.config as cfg


class ConfigGetTool(BaseTool):
    name = "osint_config_get"
    description = (
        "Read a configuration value (e.g. an API key) stored in osint-mcp config. "
        "Returns the masked value or a message saying it is not set."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "key": {
                "type": "string",
                "description": "Config key to read (e.g. 'shodan_key', 'virustotal_key').",
            },
        },
        "required": ["key"],
    }

    async def run(self, args: dict) -> str:
        key = args.get("key", "").strip()
        if not key:
            return "Error: key is required."
        val = cfg.get(key)
        if val:
            masked = val[:4] + "****" if len(val) > 4 else "****"
            return json.dumps({"key": key, "set": True, "value_masked": masked})
        return json.dumps({"key": key, "set": False})


class ConfigSetTool(BaseTool):
    name = "osint_config_set"
    description = (
        "Store a configuration value (e.g. an API key) in osint-mcp config. "
        "Values are saved to ~/.osint-mcp/config.json. "
        "Use this so the user doesn't need to leave the chat to configure API keys."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "key": {
                "type": "string",
                "description": "Config key to set (e.g. 'shodan_key').",
            },
            "value": {
                "type": "string",
                "description": "Value to store.",
            },
        },
        "required": ["key", "value"],
    }

    async def run(self, args: dict) -> str:
        key = args.get("key", "").strip()
        value = args.get("value", "").strip()
        if not key or not value:
            return "Error: both key and value are required."
        cfg.set_value(key, value)
        masked = value[:4] + "****" if len(value) > 4 else "****"
        return json.dumps({"saved": True, "key": key, "value_masked": masked})


class ConfigListTool(BaseTool):
    name = "osint_config_list"
    description = (
        "List all configuration keys stored in osint-mcp config, with masked values. "
        "Useful for checking which API keys are already configured."
    )
    input_schema = {
        "type": "object",
        "properties": {},
    }

    async def run(self, args: dict) -> str:
        data = cfg.all_keys()
        masked = {k: (v[:4] + "****" if len(v) > 4 else "****") for k, v in data.items()}
        return json.dumps({"configured_keys": masked}, indent=2)
