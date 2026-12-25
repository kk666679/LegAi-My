from __future__ import annotations

import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.mcp.exceptions import MCPAuthorizationError
from app.mcp.middleware.authentication import AuthContext
from app.models.rbac import MatterMember


class AuthorizationMiddleware:
    """Category/write authorization checks for MCP tools."""

    async def authorize(self, *, auth: AuthContext, tool_name: str, write: bool, category: str) -> None:
        if write and auth.role in {"anonymous", ""}:
            raise MCPAuthorizationError(
                f"Write tool '{tool_name}' requires authenticated actor",
                details={"tool": tool_name, "category": category},
            )
        if category == "governance" and write and auth.role not in {"admin", "super_admin", "org_admin", "user", "dev"}:
            raise MCPAuthorizationError(f"Role '{auth.role}' cannot call governance write tool '{tool_name}'")

    async def authorize_matter(
        self,
        *,
        session: AsyncSession,
        auth: AuthContext,
        matter_id: str | uuid.UUID | None,
        write: bool = False,
    ) -> None:
        if matter_id is None:
            return
        try:
            mid = matter_id if isinstance(matter_id, uuid.UUID) else uuid.UUID(str(matter_id))
        except Exception as err:
            raise MCPAuthorizationError("Invalid matter_id", details={"matter_id": str(matter_id)}) from err

        if auth.role == "dev" and str(auth.actor_id) == "00000000-0000-0000-0000-000000000001":
            return

        try:
            uid = uuid.UUID(str(auth.actor_id))
        except Exception as err:
            raise MCPAuthorizationError("Authenticated actor_id required for matter access") from err

        result = await session.execute(
            select(MatterMember).where(MatterMember.matter_id == mid, MatterMember.user_id == uid)
        )
        member = result.scalar_one_or_none()
        if member is None:
            raise MCPAuthorizationError("No access to matter", details={"matter_id": str(mid)})
        if write and member.role not in ("owner", "lead", "member"):
            raise MCPAuthorizationError("Write access required for matter", details={"matter_id": str(mid), "role": member.role})

    @staticmethod
    def as_http_error(err: MCPAuthorizationError) -> HTTPException:
        return HTTPException(status_code=403, detail=str(err))
