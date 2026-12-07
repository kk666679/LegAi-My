"""Human approval workflow service."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.agent import HumanApproval
from app.services.audit import append_audit_event

log = get_logger(__name__)


class ApprovalService:
    """Manage human approval requests for high-impact agent actions."""

    @staticmethod
    async def _require_matter_write(session: AsyncSession, matter_id: uuid.UUID, user: dict[str, Any]) -> None:
        from fastapi import HTTPException, status
        from sqlalchemy import select

        from app.models.rbac import MatterMember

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
