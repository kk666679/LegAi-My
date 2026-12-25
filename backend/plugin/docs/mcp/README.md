# MCP v2 (Legai-My)

## Package layout

- `app/mcp/config.py` - `MCPSettings` and app-settings mapping
- `app/mcp/exceptions.py` - typed MCP errors
- `app/mcp/lifecycle.py` - startup/shutdown hooks
- `app/mcp/registry.py` - in-process `MCPToolRegistry` with middleware
- `app/mcp/adapter.py` - registers internal tools on FastMCP
- `app/mcp/middleware/` - authentication, authorization, tenant context, audit, rate limiting
- `app/mcp/schemas/` - common and domain request schemas
- `app/mcp/services/` - research, drafting, regulatory, compliance, agent, governance services
- `app/mcp/tools/` - registration helpers for each domain
- `app/mcp/server.py` - composition root (`create_mcp_server`, `mcp`, `registry`, lifecycle)
- `app/mcp/tests/` - MCP unit tests (real services, no fakes)

## Runtime

- FastAPI mounts FastMCP at `/mcp` (`app.main`).
- FastAPI lifespan calls `mcp_lifecycle.startup()` and `mcp_lifecycle.shutdown()`.
- Process-level registry is created in `app/mcp/server.py`; session-scoped registries are created in `app/services/agents.py` and `app/services/citations.py` for DB-bound agent tools.
- Backward-compatible KB/Acts imports remain available through `app/mcp/kb_tools.py`.

## Tool domains

- `kb.*`, `acts.*` - KB sections and Acts
- `pg.*` - hybrid search, citation trace, statute currency, vectorizer status
- `research.search`
- `drafting.scaffold` (draft-only scaffold)
- `regulatory.search`
- `compliance.hitl_check` (fail-closed)
- `agents.dispatch` (controlled handoff to authenticated API path)
- `governance.evaluate`

## Safety defaults

- Draft-only/unverified envelopes where applicable
- HITL fail-closed baselines
- Write-tool authorization, rate limiting, audit logging
- No direct agent execution from MCP

## Verification

- `python -m pytest app/mcp/tests -v` -> 9 passed
- `pyright app/mcp` -> 0 errors
