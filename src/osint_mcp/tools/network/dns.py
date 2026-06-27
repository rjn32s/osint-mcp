"""DNS record lookup via dig."""

from __future__ import annotations

import asyncio

from osint_mcp.tools.base import BaseTool

_RECORD_TYPES = ["A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA", "PTR", "SRV", "CAA"]


class DnsTool(BaseTool):
    name = "osint_dns_lookup"
    description = (
        "Look up DNS records for a domain. "
        "Supports A, AAAA, MX, NS, TXT, CNAME, SOA, PTR, SRV, CAA record types. "
        "Uses the system dig utility."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "domain": {
                "type": "string",
                "description": "Domain name to query.",
            },
            "record_type": {
                "type": "string",
                "enum": _RECORD_TYPES + ["ALL"],
                "description": "DNS record type. Use ALL to query multiple common types.",
                "default": "A",
            },
            "nameserver": {
                "type": "string",
                "description": "Optional specific nameserver to query (e.g. 8.8.8.8).",
                "default": "",
            },
        },
        "required": ["domain"],
    }

    BINARY = "dig"
    INSTALL_MACOS = ["brew install bind"]
    INSTALL_LINUX_APT = ["sudo apt-get install -y dnsutils"]
    INSTALL_LINUX_YUM = ["sudo yum install -y bind-utils"]

    async def _dig(self, domain: str, rtype: str, ns: str) -> str:
        cmd = ["dig", "+noall", "+answer", "+ttlid", rtype, domain]
        if ns:
            cmd.insert(1, f"@{ns}")
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=15)
        return stdout.decode(errors="replace").strip()

    async def run(self, args: dict) -> str:
        domain = args.get("domain", "").strip()
        rtype = args.get("record_type", "A").upper()
        ns = args.get("nameserver", "").strip()

        if not domain:
            return "Error: domain is required."

        try:
            if rtype == "ALL":
                parts = []
                for rt in ["A", "AAAA", "MX", "NS", "TXT", "SOA"]:
                    result = await self._dig(domain, rt, ns)
                    if result:
                        parts.append(f"=== {rt} ===\n{result}")
                return "\n\n".join(parts) or f"No records found for {domain}."
            else:
                result = await self._dig(domain, rtype, ns)
                return result or f"No {rtype} records found for {domain}."
        except asyncio.TimeoutError:
            return "dig timed out."
        except Exception as e:
            return f"DNS lookup error: {e}"
