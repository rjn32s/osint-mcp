"""MCP server entry point — stdio transport."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from osint_mcp.tools.registry import register_with_mcp

mcp = FastMCP(
    "osint-mcp",
    instructions=(
        "You have access to a suite of free OSINT (Open Source Intelligence) tools. "
        "Use them to research domains, IPs, email addresses, usernames, phone numbers, "
        "URLs, and more. Always confirm targets with the user before running active scans "
        "like port scanning. Respect applicable laws and only use these tools on systems "
        "you are authorised to investigate."
    ),
)

register_with_mcp(mcp)


def serve(skip_bootstrap: bool = False) -> None:
    """Start the MCP server. Runs auto-bootstrap on first invocation."""
    if not skip_bootstrap:
        from osint_mcp.installer.auto import bootstrap_tools

        bootstrap_tools()

    mcp.run()
