"""MCP tool that reports which OSINT tools are installed."""

from __future__ import annotations

import json

from osint_mcp.tools.base import BaseTool


class InstallStatusTool(BaseTool):
    name = "osint_install_status"
    description = (
        "Check which OSINT tools are installed and available on this machine. "
        "Returns a JSON object with each tool's availability and install instructions."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "category": {
                "type": "string",
                "description": "Filter by category (network, domain, social, email, web, phone, secrets). Leave empty for all.",
                "default": "",
            },
        },
    }

    async def run(self, args: dict) -> str:
        from osint_mcp.tools.registry import get_all_tools

        category = args.get("category", "").lower().strip()
        tools = get_all_tools()

        if category:
            tools = [t for t in tools if category in type(t).__module__]

        result = {
            "total": len(tools),
            "available": sum(1 for t in tools if t.is_available()),
            "tools": [
                {
                    "name": t.name,
                    "available": t.is_available(),
                    "binary": t.BINARY,
                    "requires_key": t.REQUIRES_KEY,
                }
                for t in tools
                if t.name != "osint_install_status"
            ],
        }
        return json.dumps(result, indent=2)
