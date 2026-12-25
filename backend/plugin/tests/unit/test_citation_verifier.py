from __future__ import annotations

import uuid

import pytest

from app.agents.citation_verifier import CitationVerifier
from app.mcp.registry import MCPToolRegistry, ToolDef


class ScriptedLLM:
    def __init__(self):
        self.calls = 0

    async def json_chat(self, **kwargs):
        self.calls += 1
        if self.calls == 1:
            return {"done": False, "action": "lookup_citation", "args": {"citation": "CIT-1"}, "_usage": {"total_tokens": 5}}
        if self.calls == 2:
            return {"done": False, "action": "report_finding", "args": {"citation": "CIT-1"}, "_usage": {"total_tokens": 5}}
        return {
            "done": True,
            "finding": {
                "citation": "CIT-1",
                "claim": "test claim",
                "valid": True,
                "on_point": True,
                "in_force": True,
                "hallucinated": False,
                "severity": "low",
            },
            "_usage": {"total_tokens": 5},
        }


@pytest.mark.asyncio
async def test_citation_verifier_returns_finding():
    reg = MCPToolRegistry()

    async def lookup(args):
        return {"found": True, "results": [{"citation": args["citation"], "in_force": True, "excerpt": "test claim supported"}]}

    async def report(args):
        return {"recorded": True, "finding": args}

    reg.register(ToolDef("lookup_citation", "", lookup))
    reg.register(ToolDef("fetch_source_paragraph", "", lookup))
    reg.register(ToolDef("compare_holding_to_claim", "", lookup))
    reg.register(ToolDef("report_finding", "", report))

    agent = CitationVerifier(llm=ScriptedLLM(), tools=reg)
    result = await agent.run(matter_id=uuid.uuid4(), goal="verify", run_id=uuid.uuid4())
    assert result.draft_only is True
    assert result.needs_human_review is True
    assert result.findings
    assert result.findings[0]["hallucinated"] is False
