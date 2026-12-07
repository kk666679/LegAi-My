from __future__ import annotations

from typing import Any

from sqlalchemy import text

from app.core.db import get_sessionmaker


class RegulatoryService:
    async def search(self, *, query: str, jurisdiction: str = "MY", in_force_only: bool = True, limit: int = 10) -> dict[str, Any]:
        sm = get_sessionmaker()
        async with sm() as session:
            rows = (await session.execute(text("""
                SELECT id, source_id, citation, title, jurisdiction, in_force, left(body, 500) AS excerpt
                FROM legal_platform.legal_document
                WHERE doc_type IN ('statute','regulation')
                  AND (:jurisdiction IS NULL OR jurisdiction=:jurisdiction)
                  AND (:in_force_only = false OR in_force = true)
                  AND search_tsv @@ plainto_tsquery('simple', :q)
                ORDER BY ts_rank(search_tsv, plainto_tsquery('simple', :q)) DESC
                LIMIT :limit
            """), {"q": query, "jurisdiction": jurisdiction, "in_force_only": in_force_only, "limit": max(1,min(limit,50))})).mappings().all()
        return {"results": [dict(r) for r in rows], "count": len(rows), "draft_only": True}
