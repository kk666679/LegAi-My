from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class TenantContext:
    matter_id: str | None = None
    jurisdiction: str | None = None
    actor_id: str | None = None


class TenantContextMiddleware:
    """Extracts matter/tenant context from tool args."""

    async def resolve(self, payload: dict[str, Any]) -> TenantContext:
        matter_id = payload.get("matter_id")
        jurisdiction = payload.get("jurisdiction")
        actor_id = payload.get("actor_id") or payload.get("user_id")
        return TenantContext(
            matter_id=str(matter_id) if matter_id else None,
            jurisdiction=str(jurisdiction) if jurisdiction else None,
            actor_id=str(actor_id) if actor_id else None,
        )
