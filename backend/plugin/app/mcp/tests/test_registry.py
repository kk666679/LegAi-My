from __future__ import annotations

import pytest

from app.mcp.registry import MCPToolNotFoundError, MCPToolRegistry, ToolDef


@pytest.mark.asyncio
async def test_registry_register_call_and_describe():
    reg = MCPToolRegistry()
    async def echo(args):
        return {"ok": True, "args": args}
    reg.register(ToolDef(name="demo.echo", description="Echo", fn=echo, category="research"))
    out = await reg.call("demo.echo", {"x": 1})
    assert out["ok"] is True
    assert out["args"]["x"] == 1
    desc = reg.describe()
    assert any(d["name"] == "demo.echo" and d["category"] == "research" for d in desc)


@pytest.mark.asyncio
async def test_registry_unknown_tool():
    reg = MCPToolRegistry()
    with pytest.raises(MCPToolNotFoundError):
        await reg.call("missing.tool", {})
