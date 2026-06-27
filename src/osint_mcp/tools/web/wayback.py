"""Wayback Machine lookups."""

from __future__ import annotations

import json

import httpx

from osint_mcp.tools.base import BaseTool


class WaybackTool(BaseTool):
    name = "osint_wayback"
    description = (
        "Search the Internet Archive Wayback Machine for snapshots of a URL. "
        "Returns the closest snapshot date and availability info. "
        "No installation or API key required."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "URL to look up in the Wayback Machine.",
            },
            "timestamp": {
                "type": "string",
                "description": (
                    "Optional timestamp to find closest snapshot. "
                    "Format: YYYYMMDDHHMMSS. Defaults to most recent."
                ),
                "default": "",
            },
            "list_snapshots": {
                "type": "boolean",
                "description": "If true, return the last 20 snapshots instead of just the closest.",
                "default": False,
            },
        },
        "required": ["url"],
    }

    async def run(self, args: dict) -> str:
        url = args.get("url", "").strip()
        timestamp = args.get("timestamp", "").strip()
        list_snapshots = args.get("list_snapshots", False)
        if not url:
            return "Error: url is required."

        try:
            async with httpx.AsyncClient(timeout=20) as client:
                if list_snapshots:
                    # CDX API — fetch last 20 snapshots
                    resp = await client.get(
                        "http://web.archive.org/cdx/search/cdx",
                        params={
                            "url": url,
                            "output": "json",
                            "limit": 20,
                            "fl": "timestamp,statuscode,mimetype,length",
                            "collapse": "digest",
                        },
                    )
                    resp.raise_for_status()
                    rows = resp.json()
                    if len(rows) <= 1:
                        return f"No snapshots found for {url}."
                    header, *data = rows
                    snapshots = [dict(zip(header, row)) for row in data]
                    return json.dumps({"url": url, "snapshots": snapshots}, indent=2)
                else:
                    # Availability API
                    params = {"url": url}
                    if timestamp:
                        params["timestamp"] = timestamp
                    resp = await client.get(
                        "https://archive.org/wayback/available",
                        params=params,
                    )
                    resp.raise_for_status()
                    return json.dumps(resp.json(), indent=2)

        except httpx.HTTPStatusError as e:
            return f"Wayback Machine returned HTTP {e.response.status_code}"
        except Exception as e:
            return f"Wayback Machine lookup failed: {e}"
