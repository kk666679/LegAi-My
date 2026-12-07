from __future__ import annotations

import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_sessionmaker
from app.core.logging import get_logger
from app.mcp.registry import MCPToolRegistry, ToolDef
from app.mcp.server import mcp

log = get_logger(__name__)


def _json_default(o: Any) -> Any:
    # Convert non-JSON-native values (UUID, datetime, Decimal) safely.
    try:
        import datetime
        import decimal
        import uuid

        if isinstance(o, (uuid.UUID,)):
            return str(o)
        if isinstance(o, (datetime.datetime, datetime.date, datetime.time)):
            return o.isoformat()
        if isinstance(o, decimal.Decimal):
            return float(o)
    except Exception:
        pass
    return str(o)


def _dumps(obj: Any) -> str:
    return json.dumps(obj, default=_json_default, indent=2)


async def _table_exists(session: AsyncSession, table_name: str) -> bool:
    try:
        res = await session.execute(
            text(
                "SELECT 1 FROM information_schema.tables WHERE table_schema = ANY(current_schemas(true)) AND table_name=:t"
            ),
            {"t": table_name},
        )
        return res.first() is not None
    except Exception:
        return False


async def _resolve_document_id(session: AsyncSession, *, doc_id: int | None, source_id: str | None, citation: str | None) -> int | None:
    if doc_id is not None:
        return int(doc_id)
    if source_id or citation:
        res = await session.execute(
            text(
                "SELECT id FROM legal_platform.legal_document WHERE source_id=:s OR citation=:c ORDER BY id DESC LIMIT 1"
            ),
            {"s": source_id, "c": citation},
        )
        row = res.first()
        return int(row[0]) if row else None
    return None


@mcp.tool
async def pg_hybrid_search(
    query: str,
    matter_id: str | None = None,
    jurisdiction: str | None = None,
    legal_system: str | None = None,
    language: str | None = None,
    in_force: bool = True,
    limit: int = 10,
    query_embedding: list[float] | None = None,
) -> str:
    """Hybrid (lexical + optional dense) search over legal_platform.legal_chunk in PostgreSQL.

    Dense arm runs only if `query_embedding` is supplied and the pgai embeddings
    table exists. Results are fused with reciprocal rank fusion (RRF, k=60).
    Matter-scoped via RLS when matter_id is provided.
    """
    limit = max(1, min(int(limit), 50))
    sessionmaker = get_sessionmaker()
    try:
        async with sessionmaker() as session:
            if matter_id:
                await session.execute(
                    text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": matter_id}
                )

            # Lexical arm
            lex_sql = text(
                """
                SELECT c.id, c.document_id, c.content, c.jurisdiction, c.legal_system,
                       c.language, c.in_force, c.privilege, c.chunk_index, c.paragraph_ref,
                       c.page_ref, d.source_id, d.citation, d.title,
                       ts_rank(c.search_tsv, plainto_tsquery('simple', :q)) AS lex_score
                FROM legal_platform.legal_chunk c
                JOIN legal_platform.legal_document d ON d.id = c.document_id
                WHERE (:jurisdiction IS NULL OR c.jurisdiction = :jurisdiction)
                  AND (:legal_system IS NULL OR c.legal_system = :legal_system)
                  AND (:language IS NULL OR c.language = :language)
                  AND (:in_force IS NULL OR c.in_force = :in_force)
                  AND c.search_tsv @@ plainto_tsquery('simple', :q)
                ORDER BY lex_score DESC
                LIMIT :lim
                """
            )
            params = {
                "q": query,
                "jurisdiction": jurisdiction,
                "legal_system": legal_system,
                "language": language,
                "in_force": in_force,
                "lim": limit * 4,
            }
            lex_rows = (await session.execute(lex_sql, params)).mappings().all()

            # Rank lexical
            lex_ranked: dict[int, dict[str, Any]] = {}
            for i, r in enumerate(lex_rows, start=1):
                d = dict(r)
                d["lex_rank"] = i
                lex_ranked[int(r["id"])] = d

            # Dense arm (optional)
            dense_ranked: dict[int, int] = {}
            if query_embedding is not None and await _table_exists(session, "legal_chunk_embeddings"):
                try:
                    emb_str = "[" + ",".join(str(float(x)) for x in query_embedding) + "]"
                    dense_sql = text(
                        """
                        SELECT c.id
                        FROM legal_platform.legal_chunk c
                        JOIN legal_chunk_embeddings e ON e.id = c.id
                        WHERE (:jurisdiction IS NULL OR c.jurisdiction = :jurisdiction)
                          AND (:legal_system IS NULL OR c.legal_system = :legal_system)
                          AND (:language IS NULL OR c.language = :language)
                          AND (:in_force IS NULL OR c.in_force = :in_force)
                        ORDER BY e.embedding <=> CAST(:emb AS vector(1024))
                        LIMIT :lim
                        """
                    )
                    dense_rows = (
                        await session.execute(
                            dense_sql,
                            {
                                "emb": emb_str,
                                "jurisdiction": jurisdiction,
                                "legal_system": legal_system,
                                "language": language,
                                "in_force": in_force,
                                "lim": limit * 4,
                            },
                        )
                    ).mappings().all()
                    for i, r in enumerate(dense_rows, start=1):
                        dense_ranked[int(r["id"])] = i
                except Exception as exc:
                    log.warning("pg_hybrid_dense_arm_failed", error=str(exc))

            # Fuse
            all_ids = set(lex_ranked) | set(dense_ranked)
            fused = []
            for cid in all_ids:
                rrf = 0.0
                lr = lex_ranked.get(cid, {}).get("lex_rank")
                dr = dense_ranked.get(cid)
                if lr is not None:
                    rrf += 1.0 / (60 + lr)
                if dr is not None:
                    rrf += 1.0 / (60 + dr)
                base = lex_ranked.get(cid, {})
                fused.append(
                    {
                        "id": cid,
                        "document_id": base.get("document_id"),
                        "content": base.get("content"),
                        "jurisdiction": base.get("jurisdiction"),
                        "legal_system": base.get("legal_system"),
                        "language": base.get("language"),
                        "in_force": base.get("in_force"),
                        "privilege": base.get("privilege"),
                        "chunk_index": base.get("chunk_index"),
                        "paragraph_ref": base.get("paragraph_ref"),
                        "page_ref": base.get("page_ref"),
                        "source_id": base.get("source_id"),
                        "citation": base.get("citation"),
                        "title": base.get("title"),
                        "lex_score": float(base.get("lex_score") or 0) if base.get("lex_score") is not None else None,
                        "rrf_score": rrf,
                        "has_dense": cid in dense_ranked,
                    }
                )

            fused.sort(key=lambda x: x["rrf_score"], reverse=True)
            return _dumps({"results": fused[:limit], "count": len(fused[:limit]), "backend": "pg"})
    except Exception as exc:
        log.exception("pg_hybrid_search_failed")
        return _dumps({"error": str(exc), "results": []})


@mcp.tool
async def pg_citation_trace(
    doc_id: int | None = None,
    source_id: str | None = None,
    citation: str | None = None,
    matter_id: str | None = None,
    max_depth: int = 5,
) -> str:
    """Trace citation lineage (recursive CTE) from a document.

    Returns nodes with depth and path; cycle-safe and in_force-filtered.
    """
    max_depth = max(1, min(int(max_depth), 10))
    sessionmaker = get_sessionmaker()
    try:
        async with sessionmaker() as session:
            if matter_id:
                await session.execute(
                    text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": matter_id}
                )
            start_id = await _resolve_document_id(
                session, doc_id=doc_id, source_id=source_id, citation=citation
            )
            if start_id is None:
                return _dumps({"error": "document not found", "results": []})

            sql = text(
                """
                WITH RECURSIVE lineage AS (
                    SELECT d.id, d.citation, d.source_id, d.jurisdiction, d.in_force,
                           0 AS depth, ARRAY[d.id] AS path, NULL::text AS relation
                    FROM legal_platform.legal_document d
                    WHERE d.id = :start
                    UNION ALL
                    SELECT d.id, d.citation, d.source_id, d.jurisdiction, d.in_force,
                           l.depth + 1, l.path || d.id, e.relation
                    FROM lineage l
                    JOIN legal_platform.citation_edge e ON e.from_doc = l.id
                    JOIN legal_platform.legal_document d ON d.id = e.to_doc
                    WHERE l.depth < :max_depth
                      AND NOT (d.id = ANY(l.path))
                      AND d.in_force = true
                )
                SELECT id, citation, source_id, jurisdiction, in_force, depth, path, relation
                FROM lineage
                ORDER BY depth, id
                """
            )
            rows = (await session.execute(sql, {"start": start_id, "max_depth": max_depth})).mappings().all()
            return _dumps({"start_doc_id": start_id, "results": [dict(r) for r in rows], "count": len(rows)})
    except Exception as exc:
        log.exception("pg_citation_trace_failed")
        return _dumps({"error": str(exc), "results": []})


@mcp.tool
async def pg_statute_currency(
    source_id: str | None = None,
    citation: str | None = None,
    matter_id: str | None = None,
) -> str:
    """Check currency (in_force, dates) of a statute/document by source_id or citation."""
    if not source_id and not citation:
        return _dumps({"error": "source_id or citation required"})
    sessionmaker = get_sessionmaker()
    try:
        async with sessionmaker() as session:
            if matter_id:
                await session.execute(
                    text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": matter_id}
                )
            sql = text(
                """
                SELECT id, source_id, citation, title, jurisdiction, legal_system, language,
                       in_force, decision_date, updated_at, privilege
                FROM legal_platform.legal_document
                WHERE (source_id = :s OR citation = :c)
                ORDER BY id DESC
                LIMIT 10
                """
            )
            rows = (await session.execute(sql, {"s": source_id, "c": citation})).mappings().all()
            return _dumps({"results": [dict(r) for r in rows], "count": len(rows)})
    except Exception as exc:
        log.exception("pg_statute_currency_failed")
        return _dumps({"error": str(exc), "results": []})


@mcp.tool
async def pg_vectorizer_status() -> str:
    """Report pgai vectorizer status (and queue depth when available)."""
    sessionmaker = get_sessionmaker()
    try:
        async with sessionmaker() as session:
            # ai.vectorizer_status is a view in pgai; may not exist in all versions.
            try:
                rows = (await session.execute(text("SELECT * FROM ai.vectorizer_status"))).mappings().all()
                return _dumps({"available": True, "vectorizers": [dict(r) for r in rows]})
            except Exception as exc:
                return _dumps({"available": False, "error": str(exc), "vectorizers": []})
    except Exception as exc:
        log.exception("pg_vectorizer_status_failed")
        return _dumps({"available": False, "error": str(exc), "vectorizers": []})


# ---------------------------------------------------------------------------
# In-process registry registration (for AgentRunner / internal MCP calls)
# ---------------------------------------------------------------------------

def register_pg_tools(registry: MCPToolRegistry) -> None:
    def _wrap(fn):
        async def _inner(args: dict[str, Any]) -> dict[str, Any]:
            res = await fn(**args)
            if isinstance(res, str):
                try:
                    return json.loads(res)
                except Exception:
                    return {"result": res}
            return res if isinstance(res, dict) else {"result": res}
        return _inner

    for name, desc, fn, requires_matter in [
        ("pg.hybrid_search", "Hybrid (lexical+dense) search over legal chunks.", pg_hybrid_search, True),
        ("pg.citation_trace", "Trace citation lineage via recursive CTE.", pg_citation_trace, True),
        ("pg.statute_currency", "Check statute/document currency (in_force).", pg_statute_currency, True),
        ("pg.vectorizer_status", "Report pgai vectorizer status.", pg_vectorizer_status, False),
    ]:
        registry.register(ToolDef(name=name, description=desc, fn=_wrap(fn), category="research", requires_matter=requires_matter))
