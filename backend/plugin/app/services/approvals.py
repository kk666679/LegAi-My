"""Human approval workflow service."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.agent import AgentRun, HumanApproval
from app.models.rbac import MatterMember
from app.services.audit import append_audit_event

log = get_logger(__name__)


class ApprovalService:
    """Manage human approval requests for high-impact agent actions."""

    @staticmethod
    async def _require_matter_write(session: AsyncSession, matter_id: uuid.UUID, user: dict[str, Any]) -> None:
        from fastapi import HTTPException, status

        user_id = user.get("id")
        if user_id == "00000000-0000-0000-0000-000000000001" and user.get("role") == "dev":
            return
        try:
            uid = uuid.UUID(str(user_id))
        except (ValueError, TypeError) as err:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user ID") from err
        result = await session.execute(
            select(MatterMember).where(MatterMember.matter_id == matter_id, MatterMember.user_id == uid)
        )
        member = result.scalar_one_or_none()
        if member is None or member.role not in ("owner", "lead", "member"):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Write access required")

    @staticmethod
    async def _accessible_matter_ids(session: AsyncSession, user: dict[str, Any]) -> list[uuid.UUID] | None:
        user_id = user.get("id")
        if user_id == "00000000-0000-0000-0000-000000000001" and user.get("role") == "dev":
            return None
        try:
            uid = uuid.UUID(str(user_id))
        except (ValueError, TypeError):
            return []
        rows = (await session.execute(select(MatterMember.matter_id).where(MatterMember.user_id == uid))).all()
        return [row[0] for row in rows]

    @staticmethod
    async def create_approval(
        session: AsyncSession,
        *,
        run_id: uuid.UUID,
        matter_id: uuid.UUID,
        action: str,
        payload: dict[str, Any],
        requested_by: str | None = None,
    ) -> HumanApproval:
        approval = HumanApproval(
            run_id=run_id,
            matter_id=matter_id,
            action=action,
            payload=payload,
            status="pending",
            requested_by=requested_by,
        )
        session.add(approval)
        await session.flush()
        await append_audit_event(
            session,
            event_type="approval_requested",
            actor_id=requested_by,
            matter_id=matter_id,
            run_id=run_id,
            payload={"approval_id": str(approval.id), "action": action},
        )
        await session.commit()
        await session.refresh(approval)
        return approval

    @staticmethod
    async def get_approval(session: AsyncSession, approval_id: uuid.UUID) -> HumanApproval | None:
        return (await session.execute(select(HumanApproval).where(HumanApproval.id == approval_id))).scalar_one_or_none()

    @staticmethod
    async def list_pending(session: AsyncSession, matter_id: uuid.UUID | None = None) -> list[HumanApproval]:
        query = select(HumanApproval).where(HumanApproval.status == "pending")
        if matter_id:
            query = query.where(HumanApproval.matter_id == matter_id)
        query = query.order_by(HumanApproval.created_at.desc())
        return list((await session.execute(query)).scalars().all())

    @staticmethod
    async def list_approvals(
        session: AsyncSession,
        *,
        user: dict[str, Any],
        status: str | None = None,
        matter_id: uuid.UUID | None = None,
        agent_name: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        matter_ids = await ApprovalService._accessible_matter_ids(session, user)
        if matter_ids == []:
            return [], 0

        query = (
            select(HumanApproval, AgentRun.agent_type)
            .join(AgentRun, AgentRun.id == HumanApproval.run_id, isouter=True)
        )
        count_query = select(func.count()).select_from(HumanApproval).join(AgentRun, AgentRun.id == HumanApproval.run_id, isouter=True)

        if matter_ids is not None:
            query = query.where(HumanApproval.matter_id.in_(matter_ids))
            count_query = count_query.where(HumanApproval.matter_id.in_(matter_ids))
        if matter_id is not None:
            query = query.where(HumanApproval.matter_id == matter_id)
            count_query = count_query.where(HumanApproval.matter_id == matter_id)
        if status:
            query = query.where(HumanApproval.status == status)
            count_query = count_query.where(HumanApproval.status == status)
        if agent_name:
            like = f"%{agent_name}%"
            query = query.where(or_(AgentRun.agent_type.ilike(like), HumanApproval.action.ilike(like)))
            count_query = count_query.where(or_(AgentRun.agent_type.ilike(like), HumanApproval.action.ilike(like)))

        total = int((await session.execute(count_query)).scalar_one() or 0)
        rows = (await session.execute(query.order_by(HumanApproval.created_at.desc()).limit(limit).offset(offset))).all()
        return [ApprovalService.serialize(approval, agent_type=agent_type) for approval, agent_type in rows], total

    @staticmethod
    async def stats(session: AsyncSession, *, user: dict[str, Any]) -> dict[str, Any]:
        matter_ids = await ApprovalService._accessible_matter_ids(session, user)
        if matter_ids == []:
            return {"total": 0, "byStatus": {}, "pendingApproval": 0}

        base = select(HumanApproval.status, func.count(HumanApproval.id)).group_by(HumanApproval.status)
        if matter_ids is not None:
            base = base.where(HumanApproval.matter_id.in_(matter_ids))
        rows = (await session.execute(base)).all()
        by_status = {str(status): int(count) for status, count in rows}
        total = sum(by_status.values())
        return {
            "total": total,
            "byStatus": by_status,
            "pendingApproval": by_status.get("pending", 0),
        }

    @staticmethod
    async def get_for_user(
        session: AsyncSession, approval_id: uuid.UUID, *, user: dict[str, Any]
    ) -> dict[str, Any] | None:
        matter_ids = await ApprovalService._accessible_matter_ids(session, user)
        query = (
            select(HumanApproval, AgentRun.agent_type)
            .join(AgentRun, AgentRun.id == HumanApproval.run_id, isouter=True)
            .where(HumanApproval.id == approval_id)
        )
        if matter_ids is not None:
            query = query.where(HumanApproval.matter_id.in_(matter_ids))
        row = (await session.execute(query)).first()
        if row is None:
            return None
        approval, agent_type = row
        return ApprovalService.serialize(approval, agent_type=agent_type)

    @staticmethod
    def serialize(approval: HumanApproval, *, agent_type: str | None = None) -> dict[str, Any]:
        payload = approval.payload if isinstance(approval.payload, dict) else {}
        title = str(payload.get("title") or payload.get("summary") or approval.action.replace("_", " ").title())
        description = payload.get("description") or payload.get("reason") or approval.notes
        auth_level = payload.get("authLevel") or payload.get("auth_level")
        if not isinstance(auth_level, int):
            auth_level = 3 if approval.status == "pending" else 2
        expires_at = payload.get("expiresAt") or payload.get("expires_at")
        return {
            "id": str(approval.id),
            "runId": str(approval.run_id),
            "matterId": str(approval.matter_id),
            "actionType": str(payload.get("actionType") or approval.action),
            "agentName": str(payload.get("agentName") or agent_type or "agent"),
            "title": title,
            "description": description,
            "status": approval.status,
            "authLevel": auth_level,
            "aiModel": payload.get("aiModel"),
            "requestedBy": approval.requested_by,
            "reviewerId": approval.reviewer_id,
            "reviewedAt": approval.reviewed_at.isoformat() if approval.reviewed_at else None,
            "notes": approval.notes,
            "payload": payload,
            "createdAt": approval.created_at.isoformat() if approval.created_at else None,
            "updatedAt": (approval.reviewed_at or approval.created_at).isoformat() if (approval.reviewed_at or approval.created_at) else None,
            "expiresAt": expires_at,
        }

    @staticmethod
    async def approve(
        session: AsyncSession,
        approval_id: uuid.UUID,
        reviewer_id: str,
        notes: str | None = None,
        *,
        reviewer: dict[str, Any] | None = None,
    ) -> HumanApproval:
        approval = await ApprovalService.get_approval(session, approval_id)
        if not approval:
            raise ValueError(f"Approval not found: {approval_id}")
        if approval.status != "pending":
            raise ValueError(f"Approval already {approval.status}")
        if reviewer is not None:
            await ApprovalService._require_matter_write(session, approval.matter_id, reviewer)
        approval.status = "approved"
        approval.reviewer_id = reviewer_id
        approval.reviewed_at = datetime.now(UTC)
        approval.notes = notes
        await session.flush()
        await append_audit_event(
            session,
            event_type="approval_granted",
            actor_id=reviewer_id,
            matter_id=approval.matter_id,
            run_id=approval.run_id,
            payload={"approval_id": str(approval.id), "notes": notes},
        )
        await session.commit()
        await session.refresh(approval)
        return approval

    @staticmethod
    async def reject(
        session: AsyncSession,
        approval_id: uuid.UUID,
        reviewer_id: str,
        notes: str | None = None,
        *,
        reviewer: dict[str, Any] | None = None,
    ) -> HumanApproval:
        approval = await ApprovalService.get_approval(session, approval_id)
        if not approval:
            raise ValueError(f"Approval not found: {approval_id}")
        if approval.status != "pending":
            raise ValueError(f"Approval already {approval.status}")
        if reviewer is not None:
            await ApprovalService._require_matter_write(session, approval.matter_id, reviewer)
        approval.status = "rejected"
        approval.reviewer_id = reviewer_id
        approval.reviewed_at = datetime.now(UTC)
        approval.notes = notes
        await session.flush()
        await append_audit_event(
            session,
            event_type="approval_rejected",
            actor_id=reviewer_id,
            matter_id=approval.matter_id,
            run_id=approval.run_id,
            payload={"approval_id": str(approval.id), "notes": notes},
        )
        await session.commit()
        await session.refresh(approval)
        return approval

    @staticmethod
    async def request_changes(
        session: AsyncSession,
        approval_id: uuid.UUID,
        reviewer_id: str,
        notes: str,
    ) -> HumanApproval:
        approval = await ApprovalService.get_approval(session, approval_id)
        if not approval:
            raise ValueError(f"Approval not found: {approval_id}")
        if approval.status != "pending":
            raise ValueError(f"Approval already {approval.status}")
        approval.status = "changes_requested"
        approval.reviewer_id = reviewer_id
        approval.reviewed_at = datetime.now(UTC)
        approval.notes = notes
        await session.flush()
        await append_audit_event(
            session,
            event_type="approval_changes_requested",
            actor_id=reviewer_id,
            matter_id=approval.matter_id,
            run_id=approval.run_id,
            payload={"approval_id": str(approval.id), "notes": notes},
        )
        await session.commit()
        await session.refresh(approval)
        return approval
