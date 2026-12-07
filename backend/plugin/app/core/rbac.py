"""RBAC authorization dependencies for FastAPI."""
from __future__ import annotations

import uuid
from typing import Any

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import current_user
from app.models.rbac import MatterMember


async def require_matter_access(
    matter_id: uuid.UUID,
    user: dict[str, Any] = Depends(current_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Verify user has access to the matter. Returns user with matter role."""
    user_id = user.get("id")
    if user_id == "00000000-0000-0000-0000-000000000001" and user.get("role") == "dev":
        # Dev mode: allow access
        return {**user, "matter_role": "owner"}

    try:
        uid = uuid.UUID(str(user_id))
    except (ValueError, TypeError) as err:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user ID") from err

    result = await session.execute(
        select(MatterMember).where(MatterMember.matter_id == matter_id, MatterMember.user_id == uid)
    )
    member = result.scalar_one_or_none()
    if member is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No access to this matter")
    return {**user, "matter_role": member.role, "matter_permissions": member.permissions}


async def require_matter_write(
    matter_id: uuid.UUID,
    user: dict[str, Any] = Depends(current_user),
    session: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Verify user has write access to the matter."""
    access = await require_matter_access(matter_id, user, session)
    role = access.get("matter_role", "")
    if role not in ("owner", "lead", "member"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Write access required")
    return access


async def require_admin(user: dict[str, Any] = Depends(current_user)) -> dict[str, Any]:
    """Verify user has admin role."""
    if user.get("role") not in ("super_admin", "org_admin", "dev"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return user
