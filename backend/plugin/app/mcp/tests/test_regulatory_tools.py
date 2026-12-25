from __future__ import annotations

import pytest

from app.mcp.registry import MCPToolRegistry
from app.mcp.services.regulatory_service import RegulatoryService
from app.mcp.tools.regulatory_tools import register_regulatory_tools


@pytest.mark.asyncio
async def test_regulatory_tool_registered_real_service():
    reg = MCPToolRegistry()
    register_regulatory_tools(reg, service=RegulatoryService())
    tool = reg.get("regulatory.search")
    assert tool is not None
    assert tool.category == "regulatory"
