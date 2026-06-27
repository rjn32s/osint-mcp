"""WHOIS lookup for domain or IP."""

from __future__ import annotations

import json

from osint_mcp.tools.base import BaseTool


class WhoisTool(BaseTool):
    name = "osint_whois"
    description = (
        "Perform a WHOIS lookup for a domain name or IP address. "
        "Returns registrar, creation date, expiry, name servers, and registrant info."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "description": "Domain name (e.g. example.com) or IP address to look up.",
            }
        },
        "required": ["target"],
    }

    INSTALL_MACOS = ["brew install whois"]
    INSTALL_LINUX_APT = ["sudo apt-get install -y whois"]
    INSTALL_LINUX_YUM = ["sudo yum install -y whois"]
    INSTALL_PIP = "python-whois"

    async def run(self, args: dict) -> str:
        target = args.get("target", "").strip()
        if not target:
            return "Error: target is required."

        try:
            import whois  # python-whois

            data = whois.whois(target)
            # Convert to serialisable dict
            result = {k: str(v) if v else None for k, v in data.items()}
            return json.dumps(result, indent=2, default=str)
        except Exception as e:
            return f"WHOIS lookup failed: {e}"
