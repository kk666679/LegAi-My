from __future__ import annotations

import hashlib
import json
import uuid
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditEvent


def _hash_event(prev_hash: str | None, payload: dict) -> str:
    body = json.dumps({"prev_hash": prev_hash, "payload": payload}, sort_keys=True, default=str)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


async def append_audit_event(
    session: AsyncSession,
    *,
    event_type: str,
    actor_id: str | None,
    matter_id: UUID | None,
    run_id: UUID | None,
    payload: dict,
    note: str | None = None,
) -> AuditEvent:
    # Serialize concurrent audit inserts so the hash chain stays consistent.
    await session.execute(text("SELECT pg_advisory_xact_lock(42)"))
    prev = (
        await session.execute(select(AuditEvent.event_hash).order_by(AuditEvent.created_at.desc()).limit(1))
    ).scalar_one_or_none()
    event = AuditEvent(
        event_type=event_type,
        actor_id=actor_id,
        matter_id=matter_id,
        run_id=run_id,
        payload=payload,
        prev_hash=prev,
        event_hash=_hash_event(prev, payload),
        note=note,
    )
    session.add(event)
    await session.flush()
    return event


async def get_audit_events(session: AsyncSession, matter_id: uuid.UUID, limit: int = 100, offset: int = 0) -> list[dict]:
    """Retrieve audit events for a matter."""
    result = await session.execute(
        select(AuditEvent)
        .where(AuditEvent.matter_id == matter_id)
        .order_by(AuditEvent.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    events = result.scalars().all()
    return [
        {
            "id": str(e.id),
            "event_type": e.event_type,
            "actor_id": e.actor_id,
            "matter_id": str(e.matter_id) if e.matter_id else None,
            "run_id": str(e.run_id) if e.run_id else None,
            "payload": e.payload,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in events
    ]
