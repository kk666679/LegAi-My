from __future__ import annotations

import pytest

from app.mcp.registry import MCPToolRegistry
from app.mcp.services.agent_service import MCPAgentService
from app.mcp.tools.agent_tools import register_agent_tools


@pytest.mark.asyncio
async def test_agent_dispatch_tool_registered_real_service():
    reg = MCPToolRegistry()
    register_agent_tools(reg, service=MCPAgentService())
    out = await reg.call("agents.dispatch", {"agent_type": "legal-retrieve", "goal": "test"})
    assert out["accepted"] is False
    assert out["draft_only"] is True
    assert out["agent_type"] == "legal-retrieve"
