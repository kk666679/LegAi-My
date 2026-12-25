from __future__ import annotations

from typing import Any

from app.mcp.registry import MCPToolRegistry, ToolDef


class FastMCPAdapter:
    """Registers internal ToolDef tools onto a FastMCP server instance."""

    def __init__(self, registry: MCPToolRegistry):
        self.registry = registry

    def register_all(self, mcp_server: Any) -> int:
        count = 0
        for tool in self.registry.list_tools():
            self._register_one(mcp_server, tool)
            count += 1
        return count

    def _register_one(self, mcp_server: Any, tool: ToolDef) -> None:
        name = tool.name
        description = tool.description

        async def _handler(**kwargs: Any) -> Any:
            return await self.registry.call(name, kwargs)

        _handler.__name__ = f"mcp_{name.replace('.', '_').replace('-', '_')}"
        _handler.__doc__ = description
        # fastmcp.tool() returns decorator
        decorator = mcp_server.tool(name=name, description=description)
        decorator(_handler)
