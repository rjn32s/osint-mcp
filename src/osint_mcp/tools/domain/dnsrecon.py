"""DNS reconnaissance via dnsrecon."""

from __future__ import annotations

import asyncio

from osint_mcp.tools.base import BaseTool


class DnsReconTool(BaseTool):
    name = "osint_dnsrecon"
    description = (
        "In-depth DNS reconnaissance using dnsrecon. "
        "Performs zone transfer attempts, standard record enumeration, "
        "reverse lookups, and SRV record bruteforce."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "domain": {
                "type": "string",
                "description": "Domain to perform DNS recon on.",
            },
            "type": {
                "type": "string",
                "enum": ["std", "rvl", "brt", "axfr", "zonewalk", "auto"],
                "description": (
                    "Recon type: std=standard, axfr=zone transfer, "
                    "brt=bruteforce subdomains, auto=all safe checks."
                ),
                "default": "std",
            },
        },
        "required": ["domain"],
    }

    BINARY = "dnsrecon"
    INSTALL_PIP = "dnsrecon"
    INSTALL_LINUX_APT = ["sudo apt-get install -y dnsrecon"]

    async def run(self, args: dict) -> str:
        domain = args.get("domain", "").strip()
        recon_type = args.get("type", "std")
        if not domain:
            return "Error: domain is required."

        cmd = ["dnsrecon", "-d", domain, "-t", recon_type]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
            output = stdout.decode(errors="replace").strip()
            if not output:
                output = stderr.decode(errors="replace").strip()
            return output or "No output from dnsrecon."
        except asyncio.TimeoutError:
            return "dnsrecon timed out after 120 seconds."
        except Exception as e:
            return f"dnsrecon error: {e}"
