from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession


class MCPAgentService:
    async def dispatch(
        self,
        *,
        agent_type: str,
        goal: str,
        matter_id: str | None = None,
        payload: dict[str, Any] | None = None,
        session: AsyncSession | None = None,
        user: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Create an agent run through the real AgentService when context is available.

        Direct execution remains out of scope for MCP; this creates a queued run only.
        """
        if not matter_id:
            return {
                "accepted": False,
                "draft_only": True,
                "reason": "matter_id is required for agent dispatch",
                "agent_type": agent_type,
                "matter_id": matter_id,
                "goal": goal,
                "payload": payload or {},
            }

        if session is None or user is None:
            return {
                "accepted": False,
                "draft_only": True,
                "reason": "Agent dispatch requires authenticated matter context; use /v1/matters/{matter_id}/agents/{agent_type}/run",
                "agent_type": agent_type,
                "matter_id": matter_id,
                "goal": goal,
                "payload": payload or {},
            }

        try:
            mid = uuid.UUID(str(matter_id))
        except Exception:
            return {
                "accepted": False,
                "draft_only": True,
                "reason": "Invalid matter_id",
                "agent_type": agent_type,
                "matter_id": matter_id,
                "goal": goal,
            }

        from app.services.agents import AgentService

        run = await AgentService.create_run(session, matter_id=mid, agent_type=agent_type, goal=goal, user=user)
        return {
            "accepted": True,
            "draft_only": True,
            "run_id": str(run.id),
            "status": run.status,
            "agent_type": run.agent_type,
            "matter_id": str(run.matter_id),
            "goal": run.goal,
            "note": "Run queued; execution is performed by worker/API runtime.",
        }
