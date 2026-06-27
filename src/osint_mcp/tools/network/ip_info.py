"""IP geolocation and ASN info via ipinfo.io."""

from __future__ import annotations

import json

import httpx

from osint_mcp.tools.base import BaseTool
import osint_mcp.config as cfg


class IpInfoTool(BaseTool):
    name = "osint_ip_info"
    description = (
        "Get geolocation, ASN, ISP, and network info for an IP address using ipinfo.io. "
        "Works without an API key (limited to 50k req/month with a free key). "
        "Set config key 'ipinfo_key' for authenticated requests."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "ip": {
                "type": "string",
                "description": "IPv4 or IPv6 address to look up.",
            }
        },
        "required": ["ip"],
    }

    REQUIRES_KEY = "ipinfo_key"

    async def run(self, args: dict) -> str:
        ip = args.get("ip", "").strip()
        if not ip:
            return "Error: ip is required."

        token = cfg.get("ipinfo_key")
        url = f"https://ipinfo.io/{ip}/json"
        params = {"token": token} if token else {}

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                return json.dumps(resp.json(), indent=2)
        except httpx.HTTPStatusError as e:
            return f"ipinfo.io returned HTTP {e.response.status_code}: {e.response.text}"
        except Exception as e:
            return f"IP info lookup failed: {e}"


class AsnLookupTool(BaseTool):
    name = "osint_asn_lookup"
    description = (
        "Look up ASN (Autonomous System Number) and BGP routing info for an IP or ASN. "
        "Uses ipinfo.io — no API key required for basic lookups."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "description": "IP address or ASN (e.g. 'AS15169') to look up.",
            }
        },
        "required": ["target"],
    }

    async def run(self, args: dict) -> str:
        target = args.get("target", "").strip()
        if not target:
            return "Error: target is required."

        token = cfg.get("ipinfo_key")
        params = {"token": token} if token else {}

        try:
            async with httpx.AsyncClient(timeout=15) as client:
                if target.upper().startswith("AS"):
                    url = f"https://ipinfo.io/{target.upper()}/json"
                else:
                    url = f"https://ipinfo.io/{target}/json"
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
                # Return org / asn fields prominently
                return json.dumps(data, indent=2)
        except Exception as e:
            return f"ASN lookup failed: {e}"
