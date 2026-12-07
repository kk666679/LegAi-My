from __future__ import annotations

from typing import Any


class GovernanceService:
    async def evaluate(self, *, action: str, resource: str, actor_id: str | None = None, matter_id: str | None = None) -> dict[str, Any]:
        write_like = any(x in action.lower() for x in ["write", "delete", "ingest", "approve", "reject", "execute"])
        return {
            "draft_only": True,
            "allowed": not write_like or bool(actor_id),
            "action": action,
            "resource": resource,
            "actor_id": actor_id,
            "matter_id": matter_id,
            "reason": "Authenticated actor required for write/governance actions" if write_like and not actor_id else "Policy baseline evaluated",
        }
