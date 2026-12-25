from __future__ import annotations

from typing import Any

from app.core.logging import get_logger

log = get_logger(__name__)


class AuditMiddleware:
    """Best-effort audit/logging hook for MCP calls."""

    async def emit(self, *, tool: str, ok: bool, actor_id: str | None, matter_id: str | None, details: dict[str, Any] | None = None) -> None:
        log.info(
            "mcp_audit",
            tool=tool,
            ok=ok,
            actor_id=actor_id,
            matter_id=matter_id,
            details=details or {},
        )
