from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import current_user
from app.schemas.common import APIResponse
from app.schemas.matter import (
    AlertOut,
    AttentionOut,
    MatterCreate,
    MatterEventCreate,
    MatterListOut,
    MatterOut,
    MatterStatsOut,
    MatterTimelineEventOut,
    MatterUpdate,
)
from app.services.matters import MatterService

router = APIRouter(prefix="/v1/matters", tags=["matters"])


@router.get("", response_model=MatterListOut)
async def list_matters(
    status: str | None = None,
    matterType: str | None = Query(default=None),
    priority: str | None = None,
    assignedTo: str | None = Query(default=None),
    search: str | None = None,
    limit: int = 20,
    cursor: str | None = None,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.list_matters(
        session,
        user,
        status=status,
        matter_type=matterType,
        priority=priority,
        assigned_to=assignedTo,
        search=search,
        limit=limit,
        cursor=cursor,
    )


@router.get("/stats", response_model=MatterStatsOut)
async def matters_stats(
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.stats(session, user)


@router.get("/attention", response_model=AttentionOut)
async def matters_attention(
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.attention_required(session, user)


@router.post("", response_model=MatterOut, status_code=201)
async def create_matter(
    body: MatterCreate,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    matter = await MatterService.create(session, user, body)
    return await MatterService.get_by_id_for_user(session, matter.id, user)


@router.get("/{matter_id}", response_model=MatterOut)
async def get_matter(
    matter_id: uuid.UUID,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.get_by_id_for_user(session, matter_id, user)


@router.patch("/{matter_id}", response_model=MatterOut)
async def patch_matter(
    matter_id: uuid.UUID,
    body: MatterUpdate,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.update(session, matter_id, user, body)


@router.get("/{matter_id}/stats", response_model=MatterStatsOut)
async def get_matter_stats(
    matter_id: uuid.UUID,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.stats(session, user, matter_id=matter_id)


@router.get("/{matter_id}/timeline", response_model=list[MatterTimelineEventOut])
async def get_matter_timeline(
    matter_id: uuid.UUID,
    limit: int = 50,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.timeline(session, matter_id, user, limit=limit)


@router.post("/{matter_id}/events", status_code=201)
async def create_matter_event(
    matter_id: uuid.UUID,
    body: MatterEventCreate,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.add_event(session, matter_id, user, body)


@router.get("/{matter_id}/risk-scores")
async def get_matter_risk_scores(
    matter_id: uuid.UUID,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.risk_scores(session, matter_id, user)


@router.get("/{matter_id}/alerts", response_model=list[AlertOut])
async def get_matter_alerts(
    matter_id: uuid.UUID,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.alerts(session, matter_id, user)
