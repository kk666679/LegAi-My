from __future__ import annotations

import pytest

from app.mcp.registry import MCPToolRegistry
from app.mcp.services.compliance_service import ComplianceService
from app.mcp.tools.compliance_tools import register_compliance_tools


@pytest.mark.asyncio
async def test_compliance_tool_registered_real_service():
    reg = MCPToolRegistry()
    register_compliance_tools(reg, service=ComplianceService())
    out = await reg.call("compliance.hitl_check", {"domain": "legal", "action": "client_advice"})
    assert out["draft_only"] is True
    assert out["requires_human_review"] is True
    assert out["domain"] == "legal"
