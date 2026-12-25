from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent import AgentRun, HumanApproval
from app.models.audit import AuditEvent
from app.models.document import DocumentRecord
from app.models.matter import Matter
from app.models.rbac import MatterMember, User
from app.schemas.common import decode_cursor, encode_cursor
from app.schemas.matter import (
    MatterCreate,
    MatterEventCreate,
    MatterUpdate,
)


def _http_error(status_code: int, detail: str):
    return HTTPException(status_code=status_code, detail=detail)


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _is_dev_admin(user: dict[str, Any]) -> bool:
    return str(user.get("id")) == "00000000-0000-0000-0000-000000000001" and user.get("role") == "dev"


def _parse_user_uuid(user: dict[str, Any]) -> uuid.UUID | None:
    try:
        return uuid.UUID(str(user.get("id")))
    except (ValueError, TypeError):
        return None


def _normalize_status(value: str | None) -> str:
    raw = (value or "open").strip().lower()
    aliases = {
        "intake": "open",
        "in_progress": "active",
        "onhold": "on_hold",
        "on-hold": "on_hold",
    }
    return aliases.get(raw, raw)


def _priority(value: str | None) -> str:
    raw = (value or "medium").strip().lower()
    return raw if raw in {"low", "medium", "high", "urgent"} else "medium"


def _matter_number(matter: Matter) -> str:
    if matter.matter_number:
        return matter.matter_number
    return f"M-{str(matter.id).replace('-', '')[:8].upper()}"


def _serialize_matter(matter: Matter, *, client: dict[str, Any] | None = None) -> dict[str, Any]:
    meta = dict(matter.meta or {})
    deadline = matter.deadline_at
    if deadline is None and meta.get("deadlineAt"):
        try:
            deadline = datetime.fromisoformat(str(meta["deadlineAt"]).replace("Z", "+00:00"))
        except Exception:
            deadline = None
    opened_at = matter.opened_at or matter.created_at
    last_activity = matter.last_activity_at or matter.updated_at or matter.created_at
    out = {
        "id": matter.id,
        "client_id": matter.client_id,
        "client": client,
        "title": matter.title,
        "description": matter.description,
        "jurisdiction": matter.jurisdiction,
        "legal_system": matter.legal_system,
        "language": matter.language,
        "status": _normalize_status(matter.status),
        "matter_number": _matter_number(matter),
        "matter_type": matter.matter_type or meta.get("matterType"),
        "priority": _priority(matter.priority or meta.get("priority")),
        "court": matter.court or meta.get("court"),
        "case_number": matter.case_number or meta.get("caseNumber"),
        "assigned_to": matter.assigned_to or meta.get("assignedTo"),
        "deadline_at": deadline,
        "opened_at": opened_at,
        "last_activity_at": last_activity,
        "created_at": matter.created_at,
        "updated_at": matter.updated_at,
        "meta": meta,
    }
    # Legacy/UI convenience aliases used by existing pages.
    out["matterNumber"] = out["matter_number"]
    out["matterType"] = out["matter_type"]
    out["caseNumber"] = out["case_number"]
    out["assignedTo"] = out["assigned_to"]
    out["deadlineAt"] = out["deadline_at"]
    out["openedAt"] = out["opened_at"]
    out["lastActivityAt"] = out["last_activity_at"]
    out["clientId"] = out["client_id"]
    return out


class MatterService:
    @staticmethod
    async def _visible_matter_ids(session: AsyncSession, user: dict[str, Any]) -> list[uuid.UUID] | None:
        if _is_dev_admin(user):
            return None
        uid = _parse_user_uuid(user)
        if uid is None:
            return []
        rows = (await session.execute(select(MatterMember.matter_id).where(MatterMember.user_id == uid))).all()
        return [row[0] for row in rows]

    @staticmethod
    async def _require_access(session: AsyncSession, matter_id: uuid.UUID, user: dict[str, Any], *, write: bool = False) -> Matter:
        matter = await MatterService.get(session, matter_id)
        if matter is None:
            raise _http_error(404, "Matter not found")
        if _is_dev_admin(user):
            return matter
        uid = _parse_user_uuid(user)
        if uid is None:
            raise _http_error(401, "Invalid user ID")
        member = (
            await session.execute(
                select(MatterMember).where(MatterMember.matter_id == matter_id, MatterMember.user_id == uid)
            )
        ).scalar_one_or_none()
        if member is None:
            raise _http_error(403, "No access to this matter")
        if write and member.role not in ("owner", "lead", "member"):
            raise _http_error(403, "Write access required")
        return matter

    @staticmethod
    async def list_by_user(session: AsyncSession, user: dict[str, Any]) -> list[Matter]:
        visible = await MatterService._visible_matter_ids(session, user)
        stmt = select(Matter).order_by(Matter.created_at.desc())
        if visible is not None:
            if not visible:
                return []
            stmt = stmt.where(Matter.id.in_(visible))
        result = await session.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def list_matters(
        session: AsyncSession,
        user: dict[str, Any],
        *,
        status: str | None = None,
        matter_type: str | None = None,
        priority: str | None = None,
        assigned_to: str | None = None,
        search: str | None = None,
        limit: int = 20,
        cursor: str | None = None,
    ) -> dict[str, Any]:
        visible = await MatterService._visible_matter_ids(session, user)
        if visible == []:
            return {"matters": [], "next_cursor": None, "has_more": False, "total": 0}

        safe_limit = max(1, min(limit, 100))
        offset = 0
        if cursor:
            try:
                payload = decode_cursor(cursor)
                offset = int(payload.get("offset", 0))
            except Exception as exc:
                raise _http_error(400, "Invalid cursor") from exc

        stmt = select(Matter)
        count_stmt = select(func.count()).select_from(Matter)
        if visible is not None:
            stmt = stmt.where(Matter.id.in_(visible))
            count_stmt = count_stmt.where(Matter.id.in_(visible))

        if status:
            stmt = stmt.where(func.lower(Matter.status) == _normalize_status(status))
            count_stmt = count_stmt.where(func.lower(Matter.status) == _normalize_status(status))
        if matter_type:
            stmt = stmt.where(func.lower(func.coalesce(Matter.matter_type, "")) == matter_type.lower())
            count_stmt = count_stmt.where(func.lower(func.coalesce(Matter.matter_type, "")) == matter_type.lower())
        if priority:
            stmt = stmt.where(func.lower(func.coalesce(Matter.priority, "")) == priority.lower())
            count_stmt = count_stmt.where(func.lower(func.coalesce(Matter.priority, "")) == priority.lower())
        if assigned_to:
            stmt = stmt.where(Matter.assigned_to == assigned_to)
            count_stmt = count_stmt.where(Matter.assigned_to == assigned_to)
        if search:
            like = f"%{search.strip()}%"
            cond = or_(Matter.title.ilike(like), Matter.description.ilike(like), Matter.matter_number.ilike(like), Matter.case_number.ilike(like))
            stmt = stmt.where(cond)
            count_stmt = count_stmt.where(cond)

        total = int((await session.execute(count_stmt)).scalar_one() or 0)
        stmt = stmt.order_by(Matter.updated_at.desc().nullslast(), Matter.created_at.desc()).offset(offset).limit(safe_limit + 1)
        rows = list((await session.execute(stmt)).scalars().all())
        has_more = len(rows) > safe_limit
        items = rows[:safe_limit]
        next_cursor = encode_cursor({"offset": offset + safe_limit}) if has_more else None

        # Client summaries for visible rows only.
        client_ids = [m.client_id for m in items if m.client_id]
        clients: dict[uuid.UUID, dict[str, Any]] = {}
        if client_ids:
            from app.models.rbac import Client

            cres = await session.execute(select(Client.id, Client.name).where(Client.id.in_(client_ids)))
            clients = {row.id: {"id": row.id, "name": row.name} for row in cres.all()}

        return {
            "matters": [_serialize_matter(m, client=clients.get(m.client_id) if m.client_id else None) for m in items],
            "next_cursor": next_cursor,
            "has_more": has_more,
            "total": total,
        }

    @staticmethod
    async def get_by_id_for_user(session: AsyncSession, matter_id: uuid.UUID, user: dict[str, Any]) -> dict[str, Any]:
        matter = await MatterService._require_access(session, matter_id, user, write=False)
        client = None
        if matter.client_id:
            from app.models.rbac import Client

            row = (await session.execute(select(Client.id, Client.name).where(Client.id == matter.client_id))).first()
            if row:
                client = {"id": row.id, "name": row.name}
        return _serialize_matter(matter, client=client)

    @staticmethod
    async def create(session: AsyncSession, user: dict[str, Any], body: MatterCreate) -> Matter:
        matter = Matter(
            client_id=body.client_id,
            title=body.title,
            description=body.description,
            jurisdiction=body.jurisdiction,
            legal_system=body.legal_system,
            language=body.language,
            matter_type=body.matter_type,
            priority=body.priority or "medium",
            court=body.court,
            case_number=body.case_number,
            assigned_to=body.assigned_to,
            deadline_at=body.deadline_at,
            status="open",
            opened_at=_utcnow(),
            last_activity_at=_utcnow(),
            created_by=str(user.get("id")) if user else None,
            meta={},
        )
        session.add(matter)
        await session.flush()
        matter.matter_number = f"M-{str(matter.id).replace('-', '')[:8].upper()}"

        user_id = str(user.get("id")) if user else None
        uid = _parse_user_uuid(user)
        if uid is not None:
            # Only create membership when the referenced user exists (dev fallback may be synthetic).
            user_exists = (await session.execute(select(User.id).where(User.id == uid))).scalar_one_or_none()
            if user_exists is not None:
                session.add(
                    MatterMember(
                        matter_id=matter.id,
                        user_id=uid,
                        role="owner",
                        permissions={"read": True, "write": True, "admin": True},
                    )
                )

        from app.services.audit import append_audit_event

        await append_audit_event(
            session,
            event_type="matter.created",
            actor_id=user_id,
            matter_id=matter.id,
            run_id=None,
            payload={"title": matter.title, "status": matter.status},
        )
        await session.commit()
        await session.refresh(matter)
        return matter

    @staticmethod
    async def update(session: AsyncSession, matter_id: uuid.UUID, user: dict[str, Any], body: MatterUpdate) -> dict[str, Any]:
        matter = await MatterService._require_access(session, matter_id, user, write=True)
        changes = body.model_dump(exclude_unset=True)
        for field, value in changes.items():
            if field == "status" and value is not None:
                value = _normalize_status(str(value))
            setattr(matter, field, value)
        matter.last_activity_at = _utcnow()
        from app.services.audit import append_audit_event

        await append_audit_event(
            session,
            event_type="matter.updated",
            actor_id=str(user.get("id")),
            matter_id=matter.id,
            run_id=None,
            payload={"changes": {k: str(v) for k, v in changes.items()}},
        )
        await session.commit()
        await session.refresh(matter)
        return await MatterService.get_by_id_for_user(session, matter_id, user)

    @staticmethod
    async def get(session: AsyncSession, matter_id):
        return (await session.execute(select(Matter).where(Matter.id == matter_id))).scalar_one_or_none()

    @staticmethod
    async def stats(session: AsyncSession, user: dict[str, Any], *, matter_id: uuid.UUID | None = None) -> dict[str, Any]:
        visible = await MatterService._visible_matter_ids(session, user)
        if visible == []:
            return {"total": 0, "by_status": {}, "by_priority": {}, "by_type": {}}
        stmt = select(Matter)
        if visible is not None:
            stmt = stmt.where(Matter.id.in_(visible))
        if matter_id is not None:
            # Access check for specific matter.
            await MatterService._require_access(session, matter_id, user, write=False)
            stmt = stmt.where(Matter.id == matter_id)
        rows = list((await session.execute(stmt)).scalars().all())
        by_status: dict[str, int] = {}
        by_priority: dict[str, int] = {}
        by_type: dict[str, int] = {}
        for m in rows:
            s = _normalize_status(m.status)
            p = _priority(m.priority or (m.meta or {}).get("priority"))
            t = (m.matter_type or (m.meta or {}).get("matterType") or "UNSPECIFIED").upper()
            by_status[s] = by_status.get(s, 0) + 1
            by_priority[p] = by_priority.get(p, 0) + 1
            by_type[t] = by_type.get(t, 0) + 1
        return {"total": len(rows), "by_status": by_status, "by_priority": by_priority, "by_type": by_type}

    @staticmethod
    async def add_event(session: AsyncSession, matter_id: uuid.UUID, user: dict[str, Any], body: MatterEventCreate) -> dict[str, Any]:
        await MatterService._require_access(session, matter_id, user, write=True)
        from app.services.audit import append_audit_event

        payload = {
            "title": body.title,
            "description": body.description,
            "event_date": body.event_date.isoformat() if body.event_date else None,
            "metadata": body.metadata,
        }
        event = await append_audit_event(
            session,
            event_type=f"matter.event.{body.event_type.lower()}",
            actor_id=str(user.get("id")),
            matter_id=matter_id,
            run_id=None,
            payload=payload,
        )
        matter = await MatterService.get(session, matter_id)
        if matter is not None:
            matter.last_activity_at = _utcnow()
        await session.commit()
        return {
            "id": str(event.id),
            "matter_id": str(matter_id),
            "event_type": body.event_type,
            "title": body.title,
            "description": body.description,
            "event_date": body.event_date or event.created_at,
            "actor_id": str(user.get("id")),
            "source": "user",
            "metadata": body.metadata,
        }

    @staticmethod
    async def timeline(session: AsyncSession, matter_id: uuid.UUID, user: dict[str, Any], *, limit: int = 50) -> list[dict[str, Any]]:
        await MatterService._require_access(session, matter_id, user, write=False)
        limit = max(1, min(limit, 200))

        events: list[dict[str, Any]] = []

        # Audit events
        audit_rows = (
            await session.execute(
                select(AuditEvent).where(AuditEvent.matter_id == matter_id).order_by(AuditEvent.created_at.desc()).limit(limit)
            )
        ).scalars().all()
        for e in audit_rows:
            payload = e.payload or {}
            events.append({
                "id": str(e.id),
                "matter_id": str(matter_id),
                "event_type": e.event_type,
                "title": payload.get("title") or e.event_type.replace(".", " ").replace("_", " ").title(),
                "description": payload.get("description") or e.note,
                "event_date": e.created_at,
                "actor_id": e.actor_id,
                "source": "audit",
                "metadata": payload,
            })

        # Documents
        doc_rows = (
            await session.execute(
                select(DocumentRecord).where(DocumentRecord.matter_id == matter_id).order_by(DocumentRecord.created_at.desc()).limit(limit)
            )
        ).scalars().all()
        for d in doc_rows:
            events.append({
                "id": f"doc-{d.id}",
                "matter_id": str(matter_id),
                "event_type": "document.uploaded",
                "title": f"Document uploaded: {d.filename}",
                "description": d.doc_type,
                "event_date": d.created_at,
                "actor_id": None,
                "source": "document",
                "metadata": {"document_id": str(d.id), "filename": d.filename},
            })

        # Agent runs
        run_rows = (
            await session.execute(
                select(AgentRun).where(AgentRun.matter_id == matter_id).order_by(AgentRun.created_at.desc()).limit(limit)
            )
        ).scalars().all()
        for r in run_rows:
            events.append({
                "id": f"run-{r.id}",
                "matter_id": str(matter_id),
                "event_type": "agent.run",
                "title": f"Agent run: {r.agent_type}",
                "description": r.status,
                "event_date": r.created_at,
                "actor_id": r.created_by,
                "source": "agent",
                "metadata": {"run_id": str(r.id), "status": r.status, "agent_type": r.agent_type},
            })

        # Approvals
        appr_rows = (
            await session.execute(
                select(HumanApproval).where(HumanApproval.matter_id == matter_id).order_by(HumanApproval.created_at.desc()).limit(limit)
            )
        ).scalars().all()
        for a in appr_rows:
            events.append({
                "id": f"approval-{a.id}",
                "matter_id": str(matter_id),
                "event_type": "approval.requested" if a.status == "pending" else f"approval.{a.status}",
                "title": f"Approval: {a.action}",
                "description": a.notes,
                "event_date": a.created_at,
                "actor_id": a.requested_by,
                "source": "approval",
                "metadata": {"approval_id": str(a.id), "status": a.status, "action": a.action},
            })

        # Sort newest first and cap.
        events.sort(key=lambda x: x.get("event_date") or datetime.min.replace(tzinfo=UTC), reverse=True)
        return events[:limit]

    @staticmethod
    async def alerts(session: AsyncSession, matter_id: uuid.UUID, user: dict[str, Any]) -> list[dict[str, Any]]:
        matter = await MatterService._require_access(session, matter_id, user, write=False)
        alerts: list[dict[str, Any]] = []
        now = _utcnow()
        deadline = matter.deadline_at
        if deadline is None:
            meta = matter.meta or {}
            if meta.get("deadlineAt"):
                try:
                    deadline = datetime.fromisoformat(str(meta["deadlineAt"]).replace("Z", "+00:00"))
                except Exception:
                    deadline = None
        if deadline is not None:
            if deadline < now and _normalize_status(matter.status) not in {"closed", "archived"}:
                alerts.append({
                    "id": f"deadline-overdue-{matter.id}",
                    "matter_id": str(matter.id),
                    "title": "Matter deadline overdue",
                    "description": f"Deadline was {deadline.date().isoformat()}",
                    "severity": "high",
                    "status": "open",
                    "created_at": deadline,
                })
            elif now <= deadline <= now + timedelta(days=7):
                alerts.append({
                    "id": f"deadline-soon-{matter.id}",
                    "matter_id": str(matter.id),
                    "title": "Deadline approaching",
                    "description": f"Deadline is {deadline.date().isoformat()}",
                    "severity": "medium",
                    "status": "open",
                    "created_at": now,
                })

        # Pending approvals become actionable alerts.
        pending = (await session.execute(
            select(func.count()).select_from(HumanApproval).where(HumanApproval.matter_id == matter_id, HumanApproval.status == "pending")
        )).scalar_one() or 0
        if pending:
            alerts.append({
                "id": f"pending-approvals-{matter.id}",
                "matter_id": str(matter.id),
                "title": "Pending approvals",
                "description": f"{pending} approval(s) require review",
                "severity": "medium",
                "status": "open",
                "created_at": now,
            })
        return alerts

    @staticmethod
    async def attention_required(session: AsyncSession, user: dict[str, Any]) -> dict[str, Any]:
        # Compute from visible matters only.
        matters = await MatterService.list_by_user(session, user)
        now = _utcnow()
        soon = now + timedelta(days=8)
        overdue: list[dict[str, Any]] = []
        deadline_soon: list[dict[str, Any]] = []
        for m in matters:
            status = _normalize_status(m.status)
            if status in {"closed", "archived"}:
                continue
            deadline = m.deadline_at
            if deadline is None and (m.meta or {}).get("deadlineAt"):
                try:
                    deadline = datetime.fromisoformat(str((m.meta or {})["deadlineAt"]).replace("Z", "+00:00"))
                except Exception:
                    deadline = None
            if deadline is None:
                continue
            item = _serialize_matter(m)
            if deadline < now:
                overdue.append(item)
            elif deadline <= soon:
                deadline_soon.append(item)

        # Pending approvals visible to user.
        visible = await MatterService._visible_matter_ids(session, user)
        pending_approvals: list[dict[str, Any]] = []
        if visible != []:
            stmt = select(HumanApproval).where(HumanApproval.status == "pending").order_by(HumanApproval.created_at.desc()).limit(20)
            if visible is not None:
                stmt = stmt.where(HumanApproval.matter_id.in_(visible))
            rows = (await session.execute(stmt)).scalars().all()
            pending_approvals = [
                {
                    "id": str(a.id),
                    "matterId": str(a.matter_id),
                    "action": a.action,
                    "status": a.status,
                    "createdAt": a.created_at.isoformat() if a.created_at else None,
                }
                for a in rows
            ]

        return {
            "overdue": overdue,
            "deadline_soon": deadline_soon,
            "pending_approvals": pending_approvals,
            "high_risk": [],  # no real risk scoring service yet
        }

    @staticmethod
    async def risk_scores(session: AsyncSession, matter_id: uuid.UUID, user: dict[str, Any]) -> dict[str, Any]:
        await MatterService._require_access(session, matter_id, user, write=False)
        # Explicitly unavailable: no fabricated scores.
        return {"available": False, "items": [], "reason": "Risk scoring service not configured"}
