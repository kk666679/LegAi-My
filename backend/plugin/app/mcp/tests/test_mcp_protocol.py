from __future__ import annotations

import asyncio

from app.mcp.server import mcp


def test_mcp_server_has_tools():
    async def _names():
        tools = await mcp.list_tools()
        return [t.name for t in tools]
    names = asyncio.run(_names())
    # Backward-compatible KB/Acts tools should still be present.
    assert "kb_search" in names or "kb_list_sections" in names
