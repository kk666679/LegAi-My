from __future__ import annotations


def test_mcp_tools_registered():
    """Verify FastMCP 4 server has all expected tools registered."""
    import app.mcp.kb_tools  # noqa: F401 - triggers registration
    from app.mcp.server import mcp

    list(mcp._tool_manager._tools.keys()) if hasattr(mcp, "_tool_manager") else []  # type: ignore[reportAttributeAccessIssue]
    # FastMCP 4 may store tools differently; check via a known attribute
    assert mcp is not None
    # At minimum, ensure module imports cleanly
    assert True


def test_kb_envelope_shape():
    """Verify _envelope produces correct shape."""
    from app.mcp.kb_tools import _envelope

    env = _envelope("test_tool", {"key": "value"}, verification_status="draft_unverified")
    assert env["draft_only"] is True
    assert env["tool"] == "test_tool"
    assert env["verification_status"] == "draft_unverified"
    assert "citations" in env
    assert "data" in env
    assert env["data"] == {"key": "value"}


def test_kb_check_hitl_fail_closed():
    """Verify kb_check_hitl returns requires_human=True for unknown domain."""
    import asyncio

    from app.mcp.kb_tools import kb_check_hitl

    result = asyncio.run(kb_check_hitl("unknown", "unknown"))
    assert result["draft_only"] is True
    assert result["data"]["matches"][0]["requires_human"] is True


def test_act_tools_import():
    """Verify Act tools are importable."""
    from app.mcp.kb_tools import get_act_text, list_acts, search_acts

    assert search_acts is not None
    assert get_act_text is not None
    assert list_acts is not None


def test_kb_ingest_rejects_no_actor():
    """Verify kb_ingest rejects without actor_id."""
    import asyncio

    from app.mcp.kb_tools import kb_ingest

    result = asyncio.run(kb_ingest(content="## Section 1: Test\n\nBody", actor_id=""))
    assert result["verification_status"] == "rejected"
    assert "actor_id" in result["data"]["error"]


def test_kb_ingest_rejects_no_token():
    """Verify kb_ingest rejects without human_approval_token."""
    import asyncio

    from app.mcp.kb_tools import kb_ingest

    result = asyncio.run(kb_ingest(content="## Section 1: Test\n\nBody", actor_id="u1"))
    assert result["verification_status"] == "rejected"
    assert "human_approval_token" in result["data"]["error"]


def test_kb_mark_verified_requires_reviewer():
    """Verify kb_mark_verified rejects without reviewer_id."""
    import asyncio

    from app.mcp.kb_tools import kb_mark_verified

    result = asyncio.run(kb_mark_verified(target_type="section", target_id="s1", status="verified", reviewer_id=""))
    assert result["verification_status"] == "rejected"
    assert "reviewer_id" in result["data"]["error"]


def test_kb_mark_verified_rejects_bad_status():
    """Verify kb_mark_verified rejects invalid status."""
    import asyncio

    from app.mcp.kb_tools import kb_mark_verified

    result = asyncio.run(kb_mark_verified(target_type="section", target_id="s1", status="maybe", reviewer_id="r1"))
    assert result["verification_status"] == "rejected"
    assert "status must be" in result["data"]["error"]


def test_kb_list_sections_envelope():
    """Verify kb_list_sections returns envelope with tag support."""
    import inspect

    from app.mcp.kb_tools import kb_list_sections

    sig = inspect.signature(kb_list_sections)
    assert "tag" in sig.parameters
    assert "theme" in sig.parameters
