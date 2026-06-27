"""Email, host, and employee harvesting via theHarvester."""

from __future__ import annotations

import asyncio

from osint_mcp.tools.base import BaseTool


class TheHarvesterTool(BaseTool):
    name = "osint_harvester"
    description = (
        "Gather email addresses, hostnames, and employee names linked to a domain "
        "using theHarvester. Searches public sources: Google, Bing, DuckDuckGo, "
        "LinkedIn, Shodan, and more."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "domain": {
                "type": "string",
                "description": "Domain to harvest information about.",
            },
            "sources": {
                "type": "string",
                "description": (
                    "Comma-separated list of sources. "
                    "Default: 'bing,duckduckgo,crtsh,dnsdumpster'. "
                    "Others: google, yahoo, hunter, linkedin, shodan."
                ),
                "default": "bing,duckduckgo,crtsh,dnsdumpster",
            },
            "limit": {
                "type": "integer",
                "description": "Max results per source (default 50).",
                "default": 50,
            },
        },
        "required": ["domain"],
    }

    BINARY = "theHarvester"
    INSTALL_PIP = "theHarvester"
    INSTALL_MACOS = ["brew install theharvester"]
    INSTALL_LINUX_APT = ["sudo apt-get install -y theharvester"]

    async def run(self, args: dict) -> str:
        domain = args.get("domain", "").strip()
        sources = args.get("sources", "bing,duckduckgo,crtsh,dnsdumpster")
        limit = int(args.get("limit", 50))
        if not domain:
            return "Error: domain is required."

        cmd = [
            "theHarvester",
            "-d", domain,
            "-b", sources,
            "-l", str(limit),
        ]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=180)
            output = stdout.decode(errors="replace").strip()
            if not output:
                output = stderr.decode(errors="replace").strip()
            return output or "No output from theHarvester."
        except asyncio.TimeoutError:
            return "theHarvester timed out after 180 seconds."
        except Exception as e:
            return f"theHarvester error: {e}"
