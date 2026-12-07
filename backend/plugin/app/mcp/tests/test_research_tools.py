from __future__ import annotations

import pytest

from app.mcp.registry import MCPToolRegistry
from app.mcp.services.research_service import ResearchService
from app.mcp.tools.research_tools import register_research_tools


@pytest.mark.asyncio
async def test_research_tool_registered_real_service():
    reg = MCPToolRegistry()
    register_research_tools(reg, service=ResearchService())
    tool = reg.get("research.search")
    assert tool is not None
    assert tool.category == "research"
    assert tool.executable is True
