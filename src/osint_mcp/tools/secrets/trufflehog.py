"""Secret scanning in Git repos via TruffleHog."""

from __future__ import annotations

import asyncio

from osint_mcp.tools.base import BaseTool


class TruffleHogTool(BaseTool):
    name = "osint_scan_secrets"
    description = (
        "Scan a Git repository for exposed secrets, API keys, and credentials using TruffleHog. "
        "Works on public GitHub URLs or local repo paths. "
        "Only scan repositories you are authorised to test."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "target": {
                "type": "string",
                "description": (
                    "Git repository URL (e.g. https://github.com/org/repo) "
                    "or local path (e.g. /home/user/myrepo)."
                ),
            },
            "only_verified": {
                "type": "boolean",
                "description": "Only report verified (actively valid) secrets (default false).",
                "default": False,
            },
        },
        "required": ["target"],
    }

    BINARY = "trufflehog"
    INSTALL_PIP = "trufflehog"
    INSTALL_MACOS = ["brew install trufflehog"]
    INSTALL_LINUX_APT = ["sudo apt-get install -y trufflehog"]
    INSTALL_GO_PKG = "github.com/trufflesecurity/trufflehog/v3@latest"

    async def run(self, args: dict) -> str:
        target = args.get("target", "").strip()
        only_verified = args.get("only_verified", False)
        if not target:
            return "Error: target is required."

        cmd = ["trufflehog", "--no-update", "--json"]
        if only_verified:
            cmd.append("--only-verified")
        if target.startswith("http://") or target.startswith("https://"):
            cmd += ["git", target]
        else:
            cmd += ["filesystem", target]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=300)
            output = stdout.decode(errors="replace").strip()
            if not output:
                err = stderr.decode(errors="replace").strip()
                return err or f"No secrets found in {target}."
            lines = [l for l in output.splitlines() if l.strip()]
            return f"Found {len(lines)} potential secret(s):\n" + "\n".join(lines[:50])
        except asyncio.TimeoutError:
            return "TruffleHog timed out after 300 seconds."
        except Exception as e:
            return f"TruffleHog error: {e}"


class GitleaksTool(BaseTool):
    name = "osint_gitleaks"
    description = (
        "Scan a Git repository for hardcoded secrets using Gitleaks. "
        "Detects API keys, tokens, passwords in commits and working tree. "
        "Only scan repositories you are authorised to test."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "repo_path": {
                "type": "string",
                "description": "Local path to the Git repository to scan.",
            },
        },
        "required": ["repo_path"],
    }

    BINARY = "gitleaks"
    INSTALL_MACOS = ["brew install gitleaks"]
    INSTALL_GO_PKG = "github.com/gitleaks/gitleaks/v8@latest"
    INSTALL_LINUX_APT = ["sudo apt-get install -y gitleaks"]

    async def run(self, args: dict) -> str:
        repo_path = args.get("repo_path", "").strip()
        if not repo_path:
            return "Error: repo_path is required."

        cmd = ["gitleaks", "detect", "--source", repo_path, "--no-banner", "--report-format", "json"]

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=120)
            output = stdout.decode(errors="replace").strip()
            if proc.returncode == 0:
                return f"No leaks detected in {repo_path}."
            if not output:
                output = stderr.decode(errors="replace").strip()
            return output or "gitleaks found issues but produced no output."
        except asyncio.TimeoutError:
            return "gitleaks timed out after 120 seconds."
        except Exception as e:
            return f"gitleaks error: {e}"
