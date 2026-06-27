"""Auto-discovers all BaseTool subclasses and registers them with a FastMCP server."""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from pathlib import Path

from osint_mcp.tools.base import BaseTool


def _discover_tool_classes() -> list[type[BaseTool]]:
    """Walk the tools package tree and collect every concrete BaseTool subclass."""
    tools_pkg_path = Path(__file__).parent
    pkg_name = "osint_mcp.tools"

    collected: list[type[BaseTool]] = []

    for finder, mod_name, is_pkg in pkgutil.walk_packages(
        path=[str(tools_pkg_path)],
        prefix=pkg_name + ".",
        onerror=lambda _: None,
    ):
        try:
            module = importlib.import_module(mod_name)
        except Exception:
            continue

        for _, obj in inspect.getmembers(module, inspect.isclass):
            if (
                issubclass(obj, BaseTool)
                and obj is not BaseTool
                and not inspect.isabstract(obj)
                and hasattr(obj, "name")
                and hasattr(obj, "description")
            ):
                if obj not in collected:
                    collected.append(obj)

    return collected


def get_all_tools() -> list[BaseTool]:
    return [cls() for cls in _discover_tool_classes()]


def register_with_mcp(mcp) -> None:
    """Register all discovered tools with a FastMCP instance."""
    for tool in get_all_tools():
        # Capture tool in closure correctly.
        def make_handler(t: BaseTool):
            async def handler(**kwargs) -> str:
                return await t(kwargs)

            handler.__name__ = t.name
            handler.__doc__ = t.description
            return handler

        mcp.add_tool(
            make_handler(tool),
            name=tool.name,
            description=tool.description,
        )
