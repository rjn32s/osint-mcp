"""Port scanning via nmap."""

from __future__ import annotations

import asyncio

from osint_mcp.tools.base import BaseTool


class NmapTool(BaseTool):
    name = "osint_port_scan"
    description = (
        "Scan open ports on a host using nmap. "
        "Only use on systems you are authorised to test. "
        "Runs a non-aggressive SYN scan (-sV -T3) on the top 1000 ports by default."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "description": "IP address or hostname to scan.",
            },
            "ports": {
                "type": "string",
                "description": "Port range to scan (default: top 1000 ports). E.g. '80,443' or '1-1000'.",
                "default": "",
            },
            "timing": {
                "type": "string",
                "enum": ["T1", "T2", "T3", "T4"],
                "description": "Nmap timing template. T3 is default/normal. T4 is faster.",
                "default": "T3",
            },
        },
        "required": ["target"],
    }

    BINARY = "nmap"
    INSTALL_MACOS = ["brew install nmap"]
    INSTALL_LINUX_APT = ["sudo apt-get install -y nmap"]
    INSTALL_LINUX_YUM = ["sudo yum install -y nmap"]

    async def run(self, args: dict) -> str:
        target = args.get("target", "").strip()
        ports = args.get("ports", "").strip()
        timing = args.get("timing", "T3")

        if not target:
            return "Error: target is required."

        cmd = ["nmap", "-sV", f"-{timing}", "--open"]
        if ports:
            cmd += ["-p", ports]
        cmd.append(target)

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
            output = stdout.decode(errors="replace")
            if not output.strip():
                output = stderr.decode(errors="replace")
            return output or "No output from nmap."
        except asyncio.TimeoutError:
            return "nmap timed out after 120 seconds."
        except Exception as e:
            return f"nmap error: {e}"
