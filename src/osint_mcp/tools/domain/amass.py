"""Subdomain / attack-surface mapping via amass."""

from __future__ import annotations

import asyncio

from osint_mcp.tools.base import BaseTool


class AmassTool(BaseTool):
    name = "osint_amass"
    description = (
        "Deep subdomain and attack-surface enumeration using amass (passive mode). "
        "Queries certificate transparency, DNS, and dozens of public APIs. "
        "Slower but more thorough than subfinder."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "domain": {
                "type": "string",
                "description": "Root domain to map (e.g. example.com).",
            },
            "timeout_minutes": {
                "type": "integer",
                "description": "Max runtime in minutes (default 5).",
                "default": 5,
            },
        },
        "required": ["domain"],
    }

    BINARY = "amass"
    INSTALL_MACOS = ["brew install amass"]
    INSTALL_GO_PKG = "github.com/owasp-amass/amass/v4/...@master"

    async def run(self, args: dict) -> str:
        domain = args.get("domain", "").strip()
        timeout_min = int(args.get("timeout_minutes", 5))
        if not domain:
            return "Error: domain is required."

        cmd = ["amass", "enum", "-passive", "-d", domain, "-timeout", str(timeout_min)]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await asyncio.wait_for(
                proc.communicate(), timeout=timeout_min * 60 + 30
            )
            result = stdout.decode(errors="replace").strip()
            if not result:
                return f"No results from amass for {domain}."
            lines = sorted(set(result.splitlines()))
            return f"amass found {len(lines)} result(s) for {domain}:\n" + "\n".join(lines)
        except asyncio.TimeoutError:
            return f"amass timed out after {timeout_min} minutes."
        except Exception as e:
            return f"amass error: {e}"
