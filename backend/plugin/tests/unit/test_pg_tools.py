from __future__ import annotations

import asyncio


def test_pg_tools_import():
    import app.mcp.pg_tools  # noqa: F401
    from app.mcp.server import mcp

    async def _names():
        tools = await mcp.list_tools()
        return [t.name for t in tools]

    names = asyncio.run(_names())
    assert "pg_hybrid_search" in names
    assert "pg_citation_trace" in names
    assert "pg_statute_currency" in names
    assert "pg_vectorizer_status" in names


def test_pg_citation_trace_requires_document():
    from app.mcp.pg_tools import pg_citation_trace

    # Without a live DB this may error or return not-found; must not crash.
    result = asyncio.run(pg_citation_trace())
    assert isinstance(result, str)


def test_pg_statute_currency_requires_identifier():
    from app.mcp.pg_tools import pg_statute_currency

    result = asyncio.run(pg_statute_currency())
    assert "error" in result
