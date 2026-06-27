"""URL scanning and analysis via urlscan.io."""

from __future__ import annotations

import asyncio
import json

import httpx

from osint_mcp.tools.base import BaseTool
import osint_mcp.config as cfg


class UrlScanTool(BaseTool):
    name = "osint_urlscan"
    description = (
        "Scan and analyse a URL using urlscan.io. "
        "Returns IPs contacted, DOM screenshots, technologies detected, and threat scores. "
        "Provide 'urlscan_key' in config for higher rate limits."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "URL to scan.",
            },
            "visibility": {
                "type": "string",
                "enum": ["public", "unlisted", "private"],
                "description": "Scan visibility (default: unlisted).",
                "default": "unlisted",
            },
        },
        "required": ["url"],
    }

    REQUIRES_KEY = "urlscan_key"

    async def run(self, args: dict) -> str:
        url = args.get("url", "").strip()
        visibility = args.get("visibility", "unlisted")
        if not url:
            return "Error: url is required."

        api_key = cfg.get("urlscan_key")
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["API-Key"] = api_key

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                # Submit scan
                submit = await client.post(
                    "https://urlscan.io/api/v1/scan/",
                    headers=headers,
                    json={"url": url, "visibility": visibility},
                )
                if submit.status_code == 429:
                    return (
                        "urlscan.io rate limit hit. Set 'urlscan_key' in config for higher limits: "
                        "osint-mcp config set urlscan_key=YOUR_KEY"
                    )
                submit.raise_for_status()
                result_uuid = submit.json().get("uuid")
                result_url = f"https://urlscan.io/result/{result_uuid}/"

                # Poll for result (up to 30s)
                for _ in range(6):
                    await asyncio.sleep(5)
                    result_resp = await client.get(
                        f"https://urlscan.io/api/v1/result/{result_uuid}/"
                    )
                    if result_resp.status_code == 200:
                        data = result_resp.json()
                        page = data.get("page", {})
                        verdicts = data.get("verdicts", {})
                        summary = {
                            "url": url,
                            "result_url": result_url,
                            "screenshot": f"https://urlscan.io/screenshots/{result_uuid}.png",
                            "domain": page.get("domain"),
                            "ip": page.get("ip"),
                            "country": page.get("country"),
                            "server": page.get("server"),
                            "status": page.get("status"),
                            "malicious": verdicts.get("overall", {}).get("malicious", False),
                            "score": verdicts.get("overall", {}).get("score", 0),
                            "categories": verdicts.get("overall", {}).get("categories", []),
                            "technologies": [
                                t.get("app") for t in data.get("meta", {}).get("processors", {}).get("wappa", {}).get("data", [])
                            ],
                        }
                        return json.dumps(summary, indent=2)

                return f"Scan submitted but result not ready yet. View at: {result_url}"

        except httpx.HTTPStatusError as e:
            return f"urlscan.io returned HTTP {e.response.status_code}: {e.response.text}"
        except Exception as e:
            return f"urlscan.io error: {e}"
