"""Phone number OSINT via PhoneInfoga."""

from __future__ import annotations

import asyncio

from osint_mcp.tools.base import BaseTool


class PhoneInfogaTool(BaseTool):
    name = "osint_phone_info"
    description = (
        "Gather OSINT on a phone number using PhoneInfoga. "
        "Identifies carrier, location, line type, and searches public sources for the number. "
        "Phone number must be in E.164 format (e.g. +14155552671)."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "number": {
                "type": "string",
                "description": "Phone number in E.164 format (e.g. +14155552671).",
            },
        },
        "required": ["number"],
    }

    BINARY = "phoneinfoga"
    INSTALL_GO_PKG = "github.com/sundowndev/phoneinfoga/v2/cmd/phoneinfoga@latest"
    INSTALL_MACOS = ["brew install phoneinfoga"]

    async def run(self, args: dict) -> str:
        number = args.get("number", "").strip()
        if not number:
            return "Error: number is required."

        cmd = ["phoneinfoga", "scan", "-n", number]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60)
            output = stdout.decode(errors="replace").strip()
            if not output:
                output = stderr.decode(errors="replace").strip()
            return output or f"No results from PhoneInfoga for {number}."
        except asyncio.TimeoutError:
            return "PhoneInfoga timed out after 60 seconds."
        except Exception as e:
            return f"PhoneInfoga error: {e}"
