from __future__ import annotations

import pytest

from app.agents.base import Action, ActionSpace, LegalAgent
from app.mcp.registry import MCPToolRegistry, ToolDef


class DummyLLM:
    async def json_chat(self, **kwargs):
        return {"done": True, "finding": {"severity": "low", "ok": True}, "_usage": {"total_tokens": 10}}


class DenyAgent(LegalAgent):
    agent_type = "deny"
    allowed_actions = {"allowed_tool"}


@pytest.mark.asyncio
async def test_action_space_denies_unknown_action():
    reg = MCPToolRegistry()
    async def ok(args):
        return {"ok": True}
    reg.register(ToolDef("allowed_tool", "ok", ok))
    agent = DenyAgent(llm=DummyLLM(), tools=reg)
    with pytest.raises(PermissionError):
        await agent._act(Action(name="forbidden_tool", args={}))


def test_action_space_permits():
    space = ActionSpace({"a", "b"})
    assert space.permits(Action("a"))
    assert not space.permits(Action("c"))
