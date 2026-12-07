from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger(__name__)

# Malaysian legal abbreviation/term expansion for retrieval relevance.
LEGAL_SYNONYMS: dict[str, str] = {
    "pdpa": "personal data protection act",
    "mlj": "malayan law journal",
    "clj": "current law journal",
    "coa": "court of appeal",
    "fc": "federal court",
    "hckl": "high court kuala lumpur",
    "sdn": "sendirian",
    "bhd": "berhad",
    "mykad": "identity card",
    "ic": "identity card",
    "asean": "association of southeast asian nations",
    "lhdn": "hasil dalam negeri",
    "kwsp": "kumpulan wang simpanan pekerja",
    "socso": "pertubuhan keselamatan sosial",
    "ncii": "critical national information infrastructure",
    "nacsa": "national cyber security agency",
    "esg": "environmental social governance",
}


def expand_query(query: str) -> str:
    """Expand known abbreviations/terms with synonyms for broader recall."""
    tokens = query.split()
    expanded: list[str] = []
    for tok in tokens:
        key = tok.lower().strip(".,;:!?()[]")
        if key in LEGAL_SYNONYMS:
            expanded.append(f"{tok} or {LEGAL_SYNONYMS[key]}")
        else:
            expanded.append(tok)
    return " ".join(expanded)


class RetrievalService:
    """PostgreSQL/pgai retrieval. Qdrant is intentionally unsupported.

    Supports hybrid RRF: lexical (ts_rank) + dense (pgvector cosine) when
    embeddings are available. Falls back to lexical-only when dense arm
    has no embeddings.
    """

    def __init__(self, session: AsyncSession):
        settings = get_settings()
        if settings.retrieval_backend != "pg":
            raise RuntimeError("Qdrant has been removed; retrieval_backend must be 'pg'")
        self.session = session
        self.settings = settings

    async def hybrid_search(
        self,
        *,
        query: str,
        matter_id: str,
        jurisdiction: str | None = None,
        language: str | None = None,
        verified_only: bool = False,
        limit: int = 10,
        dense: bool = True,
    ) -> list[dict[str, Any]]:
        """Hybrid RRF search. Tries dense+lexical; falls back to lexical-only."""
        if self.session.in_transaction():
            await self.session.execute(
                text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": matter_id}
            )
        else:
            async with self.session.begin():
                await self.session.execute(
                    text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": matter_id}
                )

        expanded = expand_query(query)

        # Dense check is best-effort; if embedding column/store is not present we fall back.
        has_dense = False
        if dense:
            try:
                result = await self.session.execute(
                    text(
                        "SELECT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='legal_platform' AND table_name='legal_chunk' AND column_name='embedding')"
                    )
                )
                has_embedding_col = bool(result.scalar())
                if has_embedding_col:
                    result = await self.session.execute(
                        text(
                            "SELECT EXISTS (SELECT 1 FROM legal_platform.legal_chunk c JOIN legal_platform.legal_document d ON d.id=c.document_id WHERE c.embedding IS NOT NULL LIMIT 1)"
                        )
                    )
                    has_dense = bool(result.scalar())
            except Exception:
                has_dense = False

        if has_dense:
            try:
                return await self._hybrid_rrf(expanded, jurisdiction, language, verified_only, limit)
            except Exception as e:
                log.warning("hybrid_rrf_failed_falling_back_lexical", error=str(e))
        return await self._lexical_only(expanded, jurisdiction, language, verified_only, limit)

    async def _lexical_only(
        self, query: str, jurisdiction: str | None, language: str | None,
        verified_only: bool, limit: int,
    ) -> list[dict[str, Any]]:
        rows = (
            await self.session.execute(
                text(
                    """
                    WITH lexical AS (
                      SELECT c.id, c.document_id, c.content, c.jurisdiction, c.language, c.privilege,
                             d.source_id, d.citation, d.title, d.meta,
                             ts_rank(c.search_tsv, websearch_to_tsquery('simple', :q)) AS lex_score
                      FROM legal_platform.legal_chunk c
                      JOIN legal_platform.legal_document d ON d.id = c.document_id
                      WHERE (CAST(:jurisdiction AS text) IS NULL OR c.jurisdiction = CAST(:jurisdiction AS text))
                        AND (CAST(:language AS text) IS NULL OR c.language = CAST(:language AS text))
                        AND (CAST(:verified_only AS boolean) = false OR d.meta->>'verification_status' = 'verified')
                        AND c.search_tsv @@ websearch_to_tsquery('simple', :q)
                      ORDER BY lex_score DESC
                      LIMIT :limit * 4
                    )
                    SELECT *, 1.0/(60 + row_number() OVER (ORDER BY lex_score DESC)) AS rrf_score
                    FROM lexical
                    ORDER BY rrf_score DESC
                    LIMIT :limit
                    """
                ),
                {"q": query, "jurisdiction": jurisdiction, "language": language, "verified_only": verified_only, "limit": limit},
            )
        ).mappings().all()
        if rows:
            return [dict(r) for r in rows]
        # Fallback: plain OR of tokens for recall when strict AND returns nothing.
        tokens = [t for t in query.split() if len(t) > 1]
        if not tokens:
            return []
        or_q = " or ".join(tokens[:12])
        rows = (
            await self.session.execute(
                text(
                    """
                    WITH lexical AS (
                      SELECT c.id, c.document_id, c.content, c.jurisdiction, c.language, c.privilege,
                             d.source_id, d.citation, d.title, d.meta,
                             ts_rank(c.search_tsv, websearch_to_tsquery('simple', :q)) AS lex_score
                      FROM legal_platform.legal_chunk c
                      JOIN legal_platform.legal_document d ON d.id = c.document_id
                      WHERE (CAST(:jurisdiction AS text) IS NULL OR c.jurisdiction = CAST(:jurisdiction AS text))
                        AND (CAST(:language AS text) IS NULL OR c.language = CAST(:language AS text))
                        AND (CAST(:verified_only AS boolean) = false OR d.meta->>'verification_status' = 'verified')
                        AND c.search_tsv @@ websearch_to_tsquery('simple', :q)
                      ORDER BY lex_score DESC
                      LIMIT :limit * 4
                    )
                    SELECT *, 1.0/(60 + row_number() OVER (ORDER BY lex_score DESC)) AS rrf_score
                    FROM lexical
                    ORDER BY rrf_score DESC
                    LIMIT :limit
                    """
                ),
                {"q": or_q, "jurisdiction": jurisdiction, "language": language, "verified_only": verified_only, "limit": limit},
            )
        ).mappings().all()
        return [dict(r) for r in rows]

    async def _hybrid_rrf(
        self, query: str, jurisdiction: str | None, language: str | None,
        verified_only: bool, limit: int,
    ) -> list[dict[str, Any]]:
        rows = (
            await self.session.execute(
                text(
                    """
                    WITH params AS (
                      SELECT ai.ollama_embed(:model, :q, host => :host)::vector(1024) AS qemb
                    ),
                    lexical AS (
                      SELECT c.id,
                             ts_rank(c.search_tsv, websearch_to_tsquery('simple', :q)) AS lex_score,
                             row_number() OVER (ORDER BY ts_rank(c.search_tsv, websearch_to_tsquery('simple', :q)) DESC) AS lex_rank
                      FROM legal_platform.legal_chunk c
                      JOIN legal_platform.legal_document d ON d.id = c.document_id
                      WHERE (CAST(:jurisdiction AS text) IS NULL OR c.jurisdiction = CAST(:jurisdiction AS text))
                        AND (CAST(:language AS text) IS NULL OR c.language = CAST(:language AS text))
                        AND (CAST(:verified_only AS boolean) = false OR d.meta->>'verification_status' = 'verified')
                        AND c.search_tsv @@ websearch_to_tsquery('simple', :q)
                      ORDER BY lex_score DESC
                      LIMIT :limit * 4
                    ),
                    dense AS (
                      SELECT c.id,
                             row_number() OVER (ORDER BY c.embedding <=> (SELECT qemb FROM params)) AS dense_rank
                      FROM legal_platform.legal_chunk c
                      JOIN legal_platform.legal_document d ON d.id = c.document_id
                      WHERE c.embedding IS NOT NULL
                        AND (CAST(:jurisdiction AS text) IS NULL OR c.jurisdiction = CAST(:jurisdiction AS text))
                        AND (CAST(:language AS text) IS NULL OR c.language = CAST(:language AS text))
                        AND (CAST(:verified_only AS boolean) = false OR d.meta->>'verification_status' = 'verified')
                      ORDER BY c.embedding <=> (SELECT qemb FROM params)
                      LIMIT :limit * 4
                    ),
                    fused AS (
                      SELECT COALESCE(l.id, dn.id) AS id, l.lex_rank, dn.dense_rank
                      FROM lexical l
                      FULL OUTER JOIN dense dn ON dn.id = l.id
                    )
                    SELECT c.id, c.document_id, c.content, c.jurisdiction, c.language,
                           c.paragraph_ref, c.page_ref, c.privilege, c.chunk_index,
                           d.source_id, d.citation, d.title, d.meta,
                           COALESCE(1.0/(60 + f.lex_rank), 0) + COALESCE(1.0/(60 + f.dense_rank), 0) AS rrf_score
                    FROM fused f
                    JOIN legal_platform.legal_chunk c ON c.id = f.id
                    JOIN legal_platform.legal_document d ON d.id = c.document_id
                    ORDER BY rrf_score DESC
                    LIMIT :limit
                    """
                ),
                {
                    "q": query,
                    "model": self.settings.embedding_model,
                    "host": self.settings.ollama_host,
                    "jurisdiction": jurisdiction,
                    "language": language,
                    "verified_only": verified_only,
                    "limit": limit,
                },
            )
        ).mappings().all()
        return [dict(r) for r in rows]

    async def pgai_embed_search(
        self,
        *,
        query: str,
        matter_id: str,
        jurisdiction: str | None = None,
        language: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Search using pgai ollama embedding for query (bge-m3, 1024-dim) when available."""
        async def _run():
            await self.session.execute(
                text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": matter_id}
            )
            try:
                rows = (
                    await self.session.execute(
                        text(
                            """
                            SELECT c.id, c.document_id, c.content, d.source_id, d.citation, d.title, d.meta,
                                   1 - (c.embedding <=> ai.ollama_embed(:model, :q, host => :host)::vector(1024)) AS similarity
                            FROM legal_platform.legal_chunk c
                            JOIN legal_platform.legal_document d ON d.id = c.document_id
                            WHERE c.embedding IS NOT NULL
                              AND (CAST(:jurisdiction AS text) IS NULL OR c.jurisdiction = CAST(:jurisdiction AS text))
                              AND (CAST(:language AS text) IS NULL OR c.language = CAST(:language AS text))
                            ORDER BY c.embedding <=> ai.ollama_embed(:model, :q, host => :host)::vector(1024)
                            LIMIT :limit
                            """
                        ),
                        {
                            "q": query,
                            "model": self.settings.embedding_model,
                            "host": self.settings.ollama_host,
                            "jurisdiction": jurisdiction,
                            "language": language,
                            "limit": limit,
                        },
                    )
                ).mappings().all()
                return [dict(r) for r in rows]
            except Exception as e:
                log.warning("pgai_embed_search_failed", error=str(e))
                return await self._lexical_only(expand_query(query), jurisdiction, language, False, limit)

        if self.session.in_transaction():
            return await _run()
        async with self.session.begin():
            return await _run()