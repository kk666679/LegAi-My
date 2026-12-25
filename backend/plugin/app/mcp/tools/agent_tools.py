from __future__ import annotations

import uuid

from sqlalchemy import text

from app.core.db import get_sessionmaker
from app.mcp.registry import MCPToolRegistry, ToolDef
from app.mcp.services.agent_service import MCPAgentService


def register_agent_tools(registry: MCPToolRegistry, service: MCPAgentService | None = None) -> None:
    svc = service or MCPAgentService()

    async def agent_dispatch(args):
        payload = args if isinstance(args, dict) else {}
        auth = await registry.authentication.authenticate(payload)
        matter_id = payload.get("matter_id")
        sm = get_sessionmaker()
        async with sm() as session:
            if matter_id:
                try:
                    mid = uuid.UUID(str(matter_id))
                except Exception:
                    return {"accepted": False, "draft_only": True, "reason": "Invalid matter_id", "matter_id": matter_id}
                await registry.authorization.authorize_matter(session=session, auth=auth, matter_id=mid, write=True)
                async with session.begin():
                    await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(mid)})
            return await svc.dispatch(
                agent_type=str(payload.get("agent_type", "")),
                goal=str(payload.get("goal", "")),
                matter_id=str(matter_id) if matter_id else None,
                payload=payload.get("payload") if isinstance(payload.get("payload"), dict) else {},
                session=session,
                user=auth.as_user() if auth.authenticated else None,
            )

    registry.register(ToolDef(
        name="agents.dispatch",
        description="Request agent dispatch through controlled API path (does not execute directly).",
        fn=agent_dispatch,
        category="agents",
        write=False,
        requires_matter=True,
        matter_write=True,
        input_schema={"type": "object", "properties": {"agent_type": {"type": "string"}, "goal": {"type": "string"}, "matter_id": {"type": "string"}, "payload": {"type": "object"}}, "required": ["agent_type", "goal", "matter_id"]},
    ))
