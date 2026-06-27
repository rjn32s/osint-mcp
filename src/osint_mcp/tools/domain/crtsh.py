"""Certificate transparency log search via crt.sh."""

from __future__ import annotations

import json

import httpx

from osint_mcp.tools.base import BaseTool


class CrtShTool(BaseTool):
    name = "osint_cert_transparency"
    description = (
        "Search certificate transparency logs for a domain via crt.sh. "
        "Reveals subdomains, wildcard certs, and issuing CAs — no installation required."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "domain": {
                "type": "string",
                "description": "Domain to search (e.g. %.example.com or example.com).",
            },
            "deduplicate": {
                "type": "boolean",
                "description": "Return only unique name values (default true).",
                "default": True,
            },
        },
        "required": ["domain"],
    }

    async def run(self, args: dict) -> str:
        domain = args.get("domain", "").strip()
        dedup = args.get("deduplicate", True)
        if not domain:
            return "Error: domain is required."

        # Ensure wildcard prefix for broader coverage
        query = domain if "%" in domain else f"%.{domain}"

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(
                    "https://crt.sh/",
                    params={"q": query, "output": "json"},
                )
                resp.raise_for_status()
                entries = resp.json()

            if not entries:
                return f"No certificates found for {domain} in crt.sh."

            names: list[str] = []
            for entry in entries:
                name_value = entry.get("name_value", "")
                for name in name_value.splitlines():
                    name = name.strip().lower()
                    if name:
                        names.append(name)

            if dedup:
                names = sorted(set(names))

            summary = {
                "domain": domain,
                "total_certs": len(entries),
                "unique_names": len(set(names)),
                "names": names,
            }
            return json.dumps(summary, indent=2)

        except httpx.HTTPStatusError as e:
            return f"crt.sh returned HTTP {e.response.status_code}"
        except Exception as e:
            return f"crt.sh lookup failed: {e}"
