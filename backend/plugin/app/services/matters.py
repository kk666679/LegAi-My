from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.matter import Matter
from app.schemas.matter import MatterCreate


class MatterService:
    @staticmethod
    async def list_by_user(session: AsyncSession, user: dict) -> list[Matter]:
        """List matters accessible to user."""
        from sqlalchemy import select

        from app.models.rbac import MatterMember
        user_id = user.get("id")
        if user_id == "00000000-0000-0000-0000-000000000001" and user.get("role") == "dev":
            # Dev mode: return all matters
            result = await session.execute(select(Matter).order_by(Matter.created_at.desc()))
            return list(result.scalars().all())
        try:
            uid = uuid.UUID(str(user_id))
        except (ValueError, TypeError):
            return []
        # Get matters where user is a member
        member_result = await session.execute(
            select(MatterMember.matter_id).where(MatterMember.user_id == uid)
        )
        matter_ids = [r[0] for r in member_result.fetchall()]
        if not matter_ids:
            return []
        result = await session.execute(
            select(Matter).where(Matter.id.in_(matter_ids)).order_by(Matter.created_at.desc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def create(session: AsyncSession, user: dict, body: MatterCreate) -> Matter:
        from app.models.rbac import MatterMember, MatterRole

        matter = Matter(
            client_id=body.client_id,
            title=body.title,
            description=body.description,
            jurisdiction=body.jurisdiction,
            legal_system=body.legal_system,
            language=body.language,
            created_by=str(user.get("id")) if user else None,
        )
        session.add(matter)
        await session.flush()

        user_id = str(user.get("id")) if user else None
        if user_id:
            try:
                uid = uuid.UUID(user_id)
                session.add(
                    MatterMember(
                        matter_id=matter.id,
                        user_id=uid,
                        role=MatterRole.OWNER.value,
                        permissions={"read": True, "write": True, "admin": True},
                    )
                )
            except (ValueError, TypeError):
                # Dev/anonymous or non-UUID subject - skip membership row.
                pass

        await session.commit()
        await session.refresh(matter)
        return matter

    @staticmethod
    async def get(session: AsyncSession, matter_id):
        return (await session.execute(select(Matter).where(Matter.id == matter_id))).scalar_one_or_none()
