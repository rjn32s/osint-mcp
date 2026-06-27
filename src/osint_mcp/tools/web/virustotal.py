"""VirusTotal lookups for URLs, IPs, domains, and file hashes."""

from __future__ import annotations

import json

import httpx

from osint_mcp.tools.base import BaseTool
import osint_mcp.config as cfg

_VT_BASE = "https://www.virustotal.com/api/v3"


class VirusTotalTool(BaseTool):
    name = "osint_virustotal"
    description = (
        "Check a URL, IP address, domain, or file hash against VirusTotal's 70+ AV engines. "
        "Requires a free VirusTotal API key (4 req/min on free tier). "
        "Get yours at https://www.virustotal.com/gui/join-us "
        "then: osint-mcp config set virustotal_key=YOUR_KEY"
    )
    input_schema = {
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "description": "URL, IP address, domain, or SHA-256 / MD5 / SHA-1 file hash to check.",
            },
            "target_type": {
                "type": "string",
                "enum": ["url", "ip", "domain", "hash", "auto"],
                "description": "Type of target. Use 'auto' to let osint-mcp detect it.",
                "default": "auto",
            },
        },
        "required": ["target"],
    }

    REQUIRES_KEY = "virustotal_key"

    def _detect_type(self, target: str) -> str:
        import re

        if re.match(r"^[0-9a-fA-F]{32}$|^[0-9a-fA-F]{40}$|^[0-9a-fA-F]{64}$", target):
            return "hash"
        if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", target):
            return "ip"
        if target.startswith("http://") or target.startswith("https://"):
            return "url"
        return "domain"

    async def run(self, args: dict) -> str:
        target = args.get("target", "").strip()
        target_type = args.get("target_type", "auto")
        if not target:
            return "Error: target is required."

        api_key = cfg.get("virustotal_key")
        if not api_key:
            return (
                "VirusTotal API key not configured. "
                "Register for free at https://www.virustotal.com/gui/join-us then run:\n"
                "  osint-mcp config set virustotal_key=YOUR_KEY"
            )

        if target_type == "auto":
            target_type = self._detect_type(target)

        headers = {"x-apikey": api_key}

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                if target_type == "url":
                    import base64

                    url_id = base64.urlsafe_b64encode(target.encode()).decode().rstrip("=")
                    resp = await client.get(f"{_VT_BASE}/urls/{url_id}", headers=headers)
                elif target_type == "ip":
                    resp = await client.get(f"{_VT_BASE}/ip_addresses/{target}", headers=headers)
                elif target_type == "domain":
                    resp = await client.get(f"{_VT_BASE}/domains/{target}", headers=headers)
                else:  # hash
                    resp = await client.get(f"{_VT_BASE}/files/{target}", headers=headers)

                if resp.status_code == 404:
                    return f"No VirusTotal data found for {target}."
                if resp.status_code == 401:
                    return "Invalid VirusTotal API key. Check with: osint-mcp config get virustotal_key"
                resp.raise_for_status()

                data = resp.json().get("data", {})
                attrs = data.get("attributes", {})
                stats = attrs.get("last_analysis_stats", {})
                results = attrs.get("last_analysis_results", {})

                malicious_engines = [
                    engine for engine, result in results.items()
                    if result.get("category") == "malicious"
                ]

                summary = {
                    "target": target,
                    "type": target_type,
                    "malicious": stats.get("malicious", 0),
                    "suspicious": stats.get("suspicious", 0),
                    "harmless": stats.get("harmless", 0),
                    "undetected": stats.get("undetected", 0),
                    "detection_ratio": f"{stats.get('malicious', 0)}/{sum(stats.values())}",
                    "malicious_engines": malicious_engines[:20],
                    "reputation": attrs.get("reputation", "N/A"),
                    "last_analysis_date": attrs.get("last_analysis_date"),
                }
                return json.dumps(summary, indent=2)

        except httpx.HTTPStatusError as e:
            return f"VirusTotal returned HTTP {e.response.status_code}: {e.response.text}"
        except Exception as e:
            return f"VirusTotal lookup failed: {e}"
