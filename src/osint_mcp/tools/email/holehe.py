"""Check which social/service accounts are linked to an email via holehe."""

from __future__ import annotations

import asyncio

from osint_mcp.tools.base import BaseTool


class HoleheTool(BaseTool):
    name = "osint_email_accounts"
    description = (
        "Find social media and online service accounts associated with an email address "
        "using holehe. Checks 120+ services by attempting password-reset flows (read-only)."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "email": {
                "type": "string",
                "description": "Email address to investigate.",
            },
        },
        "required": ["email"],
    }

    BINARY = "holehe"
    INSTALL_PIP = "holehe"

    async def run(self, args: dict) -> str:
        email = args.get("email", "").strip()
        if not email:
            return "Error: email is required."

        cmd = ["holehe", "--no-color", email]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=300)
            output = stdout.decode(errors="replace").strip()
            if not output:
                output = stderr.decode(errors="replace").strip()
            return output or f"No results from holehe for {email}."
        except asyncio.TimeoutError:
            return "holehe timed out after 300 seconds."
        except Exception as e:
            return f"holehe error: {e}"
