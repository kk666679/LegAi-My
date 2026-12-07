from __future__ import annotations

# Backward-compatible KB tools module.
#
# New implementation lives in app.mcp.tools.kb_tools. This module keeps old imports
# (`from app.mcp.kb_tools import ...`) working.
from app.mcp.tools.kb_tools import *  # noqa: F401,F403
from app.mcp.tools.kb_tools import (  # noqa: F401
    _envelope,
    get_act_text,
    kb_check_hitl,
    kb_get_section,
    kb_ingest,
    kb_list_sections,
    kb_mark_verified,
    kb_search,
    kb_verify_citation,
    list_acts,
    register_kb_fastmcp,
    register_kb_tools,
    search_acts,
)
