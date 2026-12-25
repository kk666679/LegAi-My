from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.rbac import require_matter_access
from app.core.security import current_user
from app.mcp.exceptions import UnverifiedAnswerError
from app.mcp.middleware.audit import AuditMiddleware
from app.mcp.schemas.research import ResearchQuery
from app.mcp.services.research_service import ResearchService

router = APIRouter(prefix="/v1/research", tags=["research"])


@router.post("/search")
async def research_search(
    body: ResearchQuery,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    # Server-side matter authorization: never trust client-supplied tenant/actor.
    if body.matter_id:
        try:
            matter_uuid = uuid.UUID(str(body.matter_id))
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid matter_id") from exc
        await require_matter_access(matter_uuid, user, session)

    actor_id = str(user.get("email") or user.get("id"))
    tenant_id = body.matter_id

    svc = ResearchService(audit=AuditMiddleware())
    try:
        result = await svc.search(
            query=body.query,
            matter_id=body.matter_id,
            jurisdiction=body.jurisdiction,
            limit=body.limit,
            actor_id=actor_id,
            tenant_id=tenant_id,
        )
    except UnverifiedAnswerError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": exc.code, "message": exc.message, "details": exc.details},
        ) from exc
    return result
