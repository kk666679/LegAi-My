from __future__ import annotations

from typing import Any

from sqlalchemy import text

from app.core.db import get_sessionmaker


class ResearchService:
    async def search(self, *, query: str, matter_id: str | None = None, jurisdiction: str = "MY", limit: int = 10) -> dict[str, Any]:
        sm = get_sessionmaker()
        async with sm() as session:
            if matter_id:
                await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": matter_id})
            rows = (await session.execute(text("""
                SELECT c.id, c.document_id, c.content, d.source_id, d.citation, d.title,
                       ts_rank(c.search_tsv, plainto_tsquery('simple', :q)) AS score
                FROM legal_platform.legal_chunk c
                JOIN legal_platform.legal_document d ON d.id=c.document_id
                WHERE (:jurisdiction IS NULL OR c.jurisdiction=:jurisdiction)
                  AND c.search_tsv @@ plainto_tsquery('simple', :q)
                ORDER BY score DESC LIMIT :limit
            """), {"q": query, "jurisdiction": jurisdiction, "limit": max(1,min(limit,50))})).mappings().all()
        return {"results": [dict(r) for r in rows], "count": len(rows), "draft_only": True}
