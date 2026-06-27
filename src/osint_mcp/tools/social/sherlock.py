"""Username search across 300+ social platforms via Sherlock."""

from __future__ import annotations

import asyncio

from osint_mcp.tools.base import BaseTool


class SherlockTool(BaseTool):
    name = "osint_username_search"
    description = (
        "Search for a username across 300+ social media platforms and websites using Sherlock. "
        "Returns URLs where the username exists."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "username": {
                "type": "string",
                "description": "Username to search for.",
            },
            "timeout": {
                "type": "integer",
                "description": "Per-site timeout in seconds (default 10).",
                "default": 10,
            },
        },
        "required": ["username"],
    }

    BINARY = "sherlock"
    INSTALL_PIP = "sherlock-project"
    INSTALL_MACOS = ["brew install sherlock"]

    async def run(self, args: dict) -> str:
        username = args.get("username", "").strip()
        timeout = int(args.get("timeout", 10))
        if not username:
            return "Error: username is required."

        cmd = ["sherlock", "--timeout", str(timeout), "--print-found", username]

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
            return output or f"No results for username '{username}'."
        except asyncio.TimeoutError:
            return "Sherlock timed out after 300 seconds."
        except Exception as e:
            return f"Sherlock error: {e}"


class MaigretTool(BaseTool):
    name = "osint_maigret"
    description = (
        "Deep username OSINT using Maigret — searches 3000+ sites and builds a profile "
        "from the results. More thorough than Sherlock but slower."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "username": {
                "type": "string",
                "description": "Username to investigate.",
            },
        },
        "required": ["username"],
    }

    BINARY = "maigret"
    INSTALL_PIP = "maigret"

    async def run(self, args: dict) -> str:
        username = args.get("username", "").strip()
        if not username:
            return "Error: username is required."

        cmd = ["maigret", username, "--no-color", "-a"]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=600)
            output = stdout.decode(errors="replace").strip()
            return output or f"No results from maigret for '{username}'."
        except asyncio.TimeoutError:
            return "maigret timed out after 600 seconds."
        except Exception as e:
            return f"maigret error: {e}"
