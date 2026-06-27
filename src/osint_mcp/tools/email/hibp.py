"""Check email addresses against HaveIBeenPwned breach database."""

from __future__ import annotations

import json

import httpx

from osint_mcp.tools.base import BaseTool
import osint_mcp.config as cfg


class HibpTool(BaseTool):
    name = "osint_email_breach"
    description = (
        "Check if an email address appears in known data breaches using HaveIBeenPwned. "
        "Returns the list of breaches the email was involved in. "
        "A free HIBP API key (hibp_key) enables breach detail lookup; "
        "without a key only a simplified check is possible via the public endpoint."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "email": {
                "type": "string",
                "description": "Email address to check.",
            },
        },
        "required": ["email"],
    }

    REQUIRES_KEY = "hibp_key"

    async def run(self, args: dict) -> str:
        email = args.get("email", "").strip()
        if not email:
            return "Error: email is required."

        api_key = cfg.get("hibp_key")

        headers = {
            "user-agent": "osint-mcp/0.1.0",
        }
        if api_key:
            headers["hibp-api-key"] = api_key

        try:
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.get(
                    f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}",
                    headers=headers,
                    params={"truncateResponse": "false"},
                )

                if resp.status_code == 404:
                    return f"Good news: {email} was not found in any known breaches."
                if resp.status_code == 401:
                    return (
                        "HIBP API key required for detailed breach lookups. "
                        "Get a free key at https://haveibeenpwned.com/API/Key "
                        "then run: osint-mcp config set hibp_key=YOUR_KEY"
                    )
                resp.raise_for_status()

                breaches = resp.json()
                summary = {
                    "email": email,
                    "breach_count": len(breaches),
                    "breaches": [
                        {
                            "name": b.get("Name"),
                            "domain": b.get("Domain"),
                            "breach_date": b.get("BreachDate"),
                            "pwn_count": b.get("PwnCount"),
                            "data_classes": b.get("DataClasses"),
                        }
                        for b in breaches
                    ],
                }
                return json.dumps(summary, indent=2)

        except httpx.HTTPStatusError as e:
            return f"HIBP returned HTTP {e.response.status_code}: {e.response.text}"
        except Exception as e:
            return f"HIBP lookup failed: {e}"
