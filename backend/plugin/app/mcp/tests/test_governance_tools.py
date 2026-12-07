from __future__ import annotations

import pytest

from app.mcp.registry import MCPToolRegistry
from app.mcp.services.governance_service import GovernanceService
from app.mcp.tools.governance_tools import register_governance_tools


@pytest.mark.asyncio
async def test_governance_tool_registered_real_service():
    reg = MCPToolRegistry()
    register_governance_tools(reg, service=GovernanceService())
    out = await reg.call("governance.evaluate", {"action": "ingest", "resource": "kb", "actor_id": "u1"})
    assert out["draft_only"] is True
    assert out["action"] == "ingest"
    assert out["actor_id"] == "u1"
