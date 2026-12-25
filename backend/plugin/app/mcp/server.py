from __future__ import annotations

# FastMCP 4 server for Legai-My.
#
# Run standalone: python -m app.mcp.server
# Or mounted in FastAPI via mcp.http_app().
from fastmcp import FastMCP

from app.mcp.config import MCPSettings
from app.mcp.lifecycle import MCPLifecycle
from app.mcp.registry import MCPToolRegistry

settings = MCPSettings.from_app_settings()
MCP_SERVER_NAME = settings.server_name
MCP_SERVER_VERSION = settings.server_version

mcp = FastMCP(MCP_SERVER_NAME)
registry = MCPToolRegistry(default_timeout_s=settings.default_timeout_s, settings=settings)
lifecycle = MCPLifecycle(settings=settings)


def get_mcp_server_info() -> dict[str, str]:
    return {"name": MCP_SERVER_NAME, "version": MCP_SERVER_VERSION}


_CONFIGURED = False


def create_mcp_server(*, include_kb_fastmcp: bool = True) -> tuple[FastMCP, MCPToolRegistry]:
    """Create/configure MCP server and in-process registry."""
    global _CONFIGURED
    if _CONFIGURED:
        return mcp, registry
    from app.mcp.tools import (
        register_agent_tools,
        register_compliance_tools,
        register_drafting_tools,
        register_governance_tools,
        register_kb_tools,
        register_regulatory_tools,
        register_research_tools,
    )

    # Register in-process tools
    for reg in [
        register_kb_tools,
        register_research_tools,
        register_drafting_tools,
        register_regulatory_tools,
        register_compliance_tools,
        register_agent_tools,
        register_governance_tools,
    ]:
        try:
            reg(registry)
        except Exception:
            pass
    try:
        from app.mcp.pg_tools import register_pg_tools
        register_pg_tools(registry)
    except Exception:
        pass

    # Register FastMCP decorators (backward compatible KB/Acts surface)
    if include_kb_fastmcp:
        from app.mcp.tools.kb_tools import register_kb_fastmcp
        register_kb_fastmcp(mcp)

    _CONFIGURED = True
    return mcp, registry


# Configure default server at import time.
create_mcp_server(include_kb_fastmcp=True)
