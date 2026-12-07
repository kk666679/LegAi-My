from __future__ import annotations

import pytest

from app.mcp.registry import MCPToolRegistry
from app.mcp.services.drafting_service import DraftingService
from app.mcp.tools.drafting_tools import register_drafting_tools


@pytest.mark.asyncio
async def test_drafting_tool_registered_real_service():
    reg = MCPToolRegistry()
    register_drafting_tools(reg, service=DraftingService())
    out = await reg.call("drafting.scaffold", {"instruction": "draft memo", "document_type": "memo", "jurisdiction": "MY"})
    assert out["draft_only"] is True
    assert out["document_type"] == "memo"
    assert out["verification_status"] == "draft_unverified"
    assert "outline" in out
