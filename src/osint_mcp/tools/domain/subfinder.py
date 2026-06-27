"""Subdomain enumeration via subfinder."""

from __future__ import annotations

import asyncio

from osint_mcp.tools.base import BaseTool


class SubfinderTool(BaseTool):
    name = "osint_subdomain_enum"
    description = (
        "Enumerate subdomains of a domain using subfinder (passive DNS). "
        "Discovers subdomains from certificate transparency logs, DNS datasets, and public APIs — "
        "no active probing of the target."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "domain": {
                "type": "string",
                "description": "Root domain to enumerate subdomains for (e.g. example.com).",
            },
            "silent": {
                "type": "boolean",
                "description": "Return only subdomains (no progress output).",
                "default": True,
            },
        },
        "required": ["domain"],
    }

    BINARY = "subfinder"
    INSTALL_MACOS = ["brew install subfinder"]
    INSTALL_GO_PKG = "github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest"

    async def run(self, args: dict) -> str:
        domain = args.get("domain", "").strip()
        if not domain:
            return "Error: domain is required."

        cmd = ["subfinder", "-d", domain, "-silent"]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
            result = stdout.decode(errors="replace").strip()
            if not result:
                err = stderr.decode(errors="replace").strip()
                return err or f"No subdomains found for {domain}."
            lines = sorted(set(result.splitlines()))
            return f"Found {len(lines)} subdomain(s) for {domain}:\n" + "\n".join(lines)
        except asyncio.TimeoutError:
            return "subfinder timed out after 120 seconds."
        except Exception as e:
            return f"subfinder error: {e}"
