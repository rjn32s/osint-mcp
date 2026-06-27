"""Shodan host and search lookups (free tier, optional API key)."""

from __future__ import annotations

import json

import httpx

from osint_mcp.tools.base import BaseTool
import osint_mcp.config as cfg


class ShodanHostTool(BaseTool):
    name = "osint_shodan_host"
    description = (
        "Look up an IP address in Shodan to find open ports, services, banners, "
        "and vulnerabilities. Requires a free Shodan API key. "
        "Get yours at https://account.shodan.io — free accounts get 1 req/sec. "
        "Set with: osint-mcp config set shodan_key=YOUR_KEY"
    )
    input_schema = {
        "type": "object",
        "properties": {
            "ip": {
                "type": "string",
                "description": "IP address to look up on Shodan.",
            },
        },
        "required": ["ip"],
    }

    REQUIRES_KEY = "shodan_key"

    async def run(self, args: dict) -> str:
        ip = args.get("ip", "").strip()
        if not ip:
            return "Error: ip is required."

        api_key = cfg.get("shodan_key")
        if not api_key:
            return (
                "Shodan API key not configured. "
                "Register for free at https://account.shodan.io then run:\n"
                "  osint-mcp config set shodan_key=YOUR_KEY"
            )

        try:
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.get(
                    f"https://api.shodan.io/shodan/host/{ip}",
                    params={"key": api_key},
                )
                if resp.status_code == 404:
                    return f"No Shodan data found for {ip}."
                resp.raise_for_status()
                data = resp.json()
                summary = {
                    "ip": ip,
                    "hostnames": data.get("hostnames", []),
                    "country": data.get("country_name"),
                    "city": data.get("city"),
                    "org": data.get("org"),
                    "isp": data.get("isp"),
                    "os": data.get("os"),
                    "open_ports": data.get("ports", []),
                    "vulns": list(data.get("vulns", {}).keys()),
                    "services": [
                        {
                            "port": s.get("port"),
                            "transport": s.get("transport"),
                            "product": s.get("product"),
                            "version": s.get("version"),
                            "banner": (s.get("data") or "")[:200],
                        }
                        for s in data.get("data", [])
                    ],
                    "last_update": data.get("last_update"),
                }
                return json.dumps(summary, indent=2)

        except httpx.HTTPStatusError as e:
            return f"Shodan returned HTTP {e.response.status_code}: {e.response.text}"
        except Exception as e:
            return f"Shodan lookup failed: {e}"


class ShodanSearchTool(BaseTool):
    name = "osint_shodan_search"
    description = (
        "Search Shodan using a query string to find internet-connected devices. "
        "Example queries: 'apache country:US', 'port:22 org:Google'. "
        "Requires a free Shodan API key."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Shodan search query.",
            },
            "limit": {
                "type": "integer",
                "description": "Max results to return (default 10, max 100 on free tier).",
                "default": 10,
            },
        },
        "required": ["query"],
    }

    REQUIRES_KEY = "shodan_key"

    async def run(self, args: dict) -> str:
        query = args.get("query", "").strip()
        limit = int(args.get("limit", 10))
        if not query:
            return "Error: query is required."

        api_key = cfg.get("shodan_key")
        if not api_key:
            return (
                "Shodan API key not configured. "
                "Register for free at https://account.shodan.io then run:\n"
                "  osint-mcp config set shodan_key=YOUR_KEY"
            )

        try:
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.get(
                    "https://api.shodan.io/shodan/host/search",
                    params={"key": api_key, "query": query, "minify": True},
                )
                resp.raise_for_status()
                data = resp.json()
                matches = data.get("matches", [])[:limit]
                summary = {
                    "query": query,
                    "total": data.get("total", 0),
                    "returned": len(matches),
                    "results": [
                        {
                            "ip": m.get("ip_str"),
                            "port": m.get("port"),
                            "org": m.get("org"),
                            "country": m.get("location", {}).get("country_name"),
                            "product": m.get("product"),
                        }
                        for m in matches
                    ],
                }
                return json.dumps(summary, indent=2)

        except httpx.HTTPStatusError as e:
            return f"Shodan returned HTTP {e.response.status_code}: {e.response.text}"
        except Exception as e:
            return f"Shodan search failed: {e}"
