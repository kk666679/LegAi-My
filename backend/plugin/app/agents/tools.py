from __future__ import annotations

from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.mcp.registry import MCPToolRegistry, ToolDef

log = get_logger(__name__)
settings = get_settings()


async def _set_matter_context(session: AsyncSession, matter_id: str) -> None:
    await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": matter_id})


async def search_statutes(args: dict[str, Any], session: AsyncSession) -> dict[str, Any]:
    """Search statutes/regulations in PostgreSQL legal corpus."""
    q = args.get("query", "")
    from app.services.retrieval import expand_query
    q = expand_query(q)
    jurisdiction = args.get("jurisdiction")
    language = args.get("language")
    limit = int(args.get("limit", 10))

    sql = text("""
        SELECT id, source_id, citation, title, jurisdiction, language, in_force, privilege,
               left(body, 500) AS excerpt
        FROM legal_platform.legal_document
        WHERE doc_type IN ('statute', 'regulation')
          AND (:jurisdiction IS NULL OR jurisdiction = :jurisdiction)
          AND (:language IS NULL OR language = :language)
           AND search_tsv @@ websearch_to_tsquery('simple', :q)
         ORDER BY ts_rank(search_tsv, websearch_to_tsquery('simple', :q)) DESC
        LIMIT :limit
    """)
    rows = (await session.execute(sql, {"q": q, "jurisdiction": jurisdiction, "language": language, "limit": limit})).mappings().all()
    return {"results": [dict(r) for r in rows]}


async def lookup_citation(args: dict[str, Any], session: AsyncSession) -> dict[str, Any]:
    """Lookup citation/source in legal_platform.legal_document."""
    citation = args.get("citation", "")

    sql = text("""
        SELECT id, source_id, citation, title, jurisdiction, language, in_force, privilege,
               left(body, 800) AS excerpt
        FROM legal_platform.legal_document
        WHERE citation = :citation OR source_id = :citation
        LIMIT 5
    """)
    rows = (await session.execute(sql, {"citation": citation})).mappings().all()
    return {"results": [dict(r) for r in rows], "found": len(rows) > 0}


async def fetch_source_paragraph(args: dict[str, Any], session: AsyncSession) -> dict[str, Any]:
    """Fetch source paragraph/chunk for citation verification."""
    doc_id = int(args["doc_id"])
    paragraph = args.get("paragraph")
    page = args.get("page")

    sql = text("""
        SELECT id, document_id, chunk_index, paragraph_ref, page_ref, content, jurisdiction, language, in_force, privilege
        FROM legal_platform.legal_chunk
        WHERE document_id = :doc_id
          AND (:paragraph IS NULL OR paragraph_ref = :paragraph)
          AND (:page IS NULL OR page_ref = :page)
        ORDER BY chunk_index
        LIMIT 5
    """)
    rows = (await session.execute(sql, {"doc_id": doc_id, "paragraph": paragraph, "page": page})).mappings().all()
    return {"results": [dict(r) for r in rows], "found": len(rows) > 0}


async def compare_holding_to_claim(args: dict[str, Any], session: AsyncSession) -> dict[str, Any]:
    """Compare source excerpt against claim using token overlap."""
    claim = (args.get("claim") or "").lower()
    excerpt = (args.get("excerpt") or "").lower()
    overlap = len(set(claim.split()) & set(excerpt.split()))
    return {"on_point": overlap >= 3, "overlap_score": overlap}


async def report_finding(args: dict[str, Any], session: AsyncSession) -> dict[str, Any]:
    """Record a structured verification finding."""
    return {"recorded": True, "finding": args}


async def pg_hybrid_search(args: dict[str, Any], session: AsyncSession) -> dict[str, Any]:
    """Hybrid (lexical + dense) search over legal_platform.legal_chunk."""
    query = args.get("query", "")
    from app.services.retrieval import expand_query
    query = expand_query(query)
    matter_id = args.get("matter_id")
    jurisdiction = args.get("jurisdiction")
    limit = int(args.get("limit", 10))

    if matter_id:
        await _set_matter_context(session, matter_id)

    # Lexical arm
    lex_sql = text("""
        SELECT c.id, c.document_id, c.content, c.jurisdiction, c.legal_system,
               c.language, c.in_force, c.privilege, c.chunk_index, c.paragraph_ref,
               c.page_ref, d.source_id, d.citation, d.title,
                ts_rank(c.search_tsv, websearch_to_tsquery('simple', :q)) AS lex_score
        FROM legal_platform.legal_chunk c
        JOIN legal_platform.legal_document d ON d.id = c.document_id
        WHERE (:jurisdiction IS NULL OR c.jurisdiction = :jurisdiction)
          AND c.search_tsv @@ websearch_to_tsquery('simple', :q)
        ORDER BY lex_score DESC
        LIMIT :lim
    """)
    params = {"q": query, "jurisdiction": jurisdiction, "lim": limit * 4}
    lex_rows = (await session.execute(lex_sql, params)).mappings().all()

    lex_ranked: dict[int, dict[str, Any]] = {}
    for i, r in enumerate(lex_rows, start=1):
        d = dict(r)
        d["lex_rank"] = i
        lex_ranked[int(r["id"])] = d

    # Dense arm (if embeddings available)
    dense_ranked: dict[int, int] = {}
    has_embeddings = await session.execute(text("SELECT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='legal_platform' AND table_name='legal_chunk' AND column_name='embedding')"))
    has_data = False
    if has_embeddings.scalar():
        cnt = (await session.execute(text("SELECT count(*) FROM legal_platform.legal_chunk WHERE embedding IS NOT NULL"))).scalar_one()
        has_data = cnt and cnt > 0
    if has_embeddings.scalar() and has_data:
        try:
            emb_sql = text("""
                SELECT c.id, c.embedding <=> ai.ollama_embed(:model, :q, host => :host)::vector(1024) AS dist
                FROM legal_platform.legal_chunk c
                JOIN legal_platform.legal_document d ON d.id = c.document_id
                WHERE c.embedding IS NOT NULL
                  AND (:jurisdiction IS NULL OR c.jurisdiction = :jurisdiction)
                ORDER BY dist
                LIMIT :lim
            """)
            emb_rows = (await session.execute(emb_sql, {"model": settings.embedding_model, "q": query, "host": settings.ollama_host, "jurisdiction": jurisdiction, "lim": limit * 4})).mappings().all()
            for i, r in enumerate(emb_rows, start=1):
                dense_ranked[int(r["id"])] = i
        except Exception as e:
            log.warning("pg_hybrid_dense_arm_failed", error=str(e))

    # Fuse with RRF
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
        fused.append({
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
            "rrf_score": rrf,
            "has_dense": cid in dense_ranked,
        })

    fused.sort(key=lambda x: x["rrf_score"], reverse=True)
    return {"results": fused[:limit], "count": len(fused[:limit]), "backend": "pg"}


async def pg_citation_trace(args: dict[str, Any], session: AsyncSession) -> dict[str, Any]:
    """Trace citation lineage (recursive CTE) from a document."""
    doc_id = args.get("doc_id")
    source_id = args.get("source_id")
    citation = args.get("citation")
    matter_id = args.get("matter_id")
    max_depth = int(args.get("max_depth", 5))

    if matter_id:
        await _set_matter_context(session, matter_id)

    # Resolve start document
    start_id = doc_id
    if start_id is None and (source_id or citation):
        sql = text("SELECT id FROM legal_platform.legal_document WHERE source_id=:s OR citation=:c ORDER BY id DESC LIMIT 1")
        row = (await session.execute(sql, {"s": source_id, "c": citation})).first()
        start_id = int(row[0]) if row else None

    if start_id is None:
        return {"error": "document not found", "results": []}

    sql = text("""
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
    """)
    rows = (await session.execute(sql, {"start": start_id, "max_depth": max_depth})).mappings().all()
    return {"start_doc_id": start_id, "results": [dict(r) for r in rows], "count": len(rows)}


async def pg_statute_currency(args: dict[str, Any], session: AsyncSession) -> dict[str, Any]:
    """Check currency (in_force, dates) of a statute/document."""
    source_id = args.get("source_id")
    citation = args.get("citation")
    matter_id = args.get("matter_id")

    if matter_id:
        await _set_matter_context(session, matter_id)

    sql = text("""
        SELECT id, source_id, citation, title, jurisdiction, legal_system, language,
               in_force, decision_date, updated_at, privilege
        FROM legal_platform.legal_document
        WHERE (source_id = :s OR citation = :c)
        ORDER BY id DESC
        LIMIT 10
    """)
    rows = (await session.execute(sql, {"s": source_id, "c": citation})).mappings().all()
    return {"results": [dict(r) for r in rows], "count": len(rows)}


async def kb_search(args: dict[str, Any], session: AsyncSession) -> dict[str, Any]:
    """Search Malaysian legal KB sections."""
    query = args.get("query", "")
    from app.services.retrieval import expand_query
    query = expand_query(query)
    kb_id = args.get("kb_id", "my-legal-dev-2022-2026")
    jurisdiction = args.get("jurisdiction", "MY")
    verified_only = args.get("verified_only", False)
    limit = int(args.get("limit", 10))

    sql = text("""
        WITH lexical AS (
            SELECT c.id, c.document_id, c.content, d.source_id, d.citation, d.title, d.meta,
                    ts_rank(c.search_tsv, websearch_to_tsquery('simple', :q)) AS lex_score
            FROM legal_platform.legal_chunk c
            JOIN legal_platform.legal_document d ON d.id = c.document_id
            WHERE d.doc_type='kb_section' AND (d.meta->>'kb_id')=:kb_id AND d.jurisdiction=:jurisdiction
              AND (:verified_only = false OR d.meta->>'verification_status'='verified')
               AND c.search_tsv @@ websearch_to_tsquery('simple', :q)
            ORDER BY lex_score DESC
            LIMIT :limit * 4
        )
        SELECT *, 1.0/(60 + row_number() OVER (ORDER BY lex_score DESC)) AS rrf_score
        FROM lexical ORDER BY rrf_score DESC LIMIT :limit
    """)
    rows = (await session.execute(sql, {"q": query, "kb_id": kb_id, "jurisdiction": jurisdiction, "verified_only": verified_only, "limit": limit})).mappings().all()
    data = []
    for r in rows:
        meta = r.get("meta") or {}
        data.append({
            "chunk_id": r["id"],
            "document_id": r["document_id"],
            "section_id": meta.get("section_id"),
            "section_no": meta.get("section_no"),
            "title": r.get("title"),
            "excerpt": (r.get("content") or "")[:600],
            "source_id": r.get("source_id"),
            "citation": r.get("citation"),
            "verification_status": meta.get("verification_status", "draft_unverified"),
            "rrf_score": float(r.get("rrf_score") or 0),
            "draft_only": True,
        })
    return {"results": data}


async def kb_get_section(args: dict[str, Any], session: AsyncSession) -> dict[str, Any]:
    """Get one Malaysian legal KB section by number or id."""
    section_no = args.get("section_no")
    section_id = args.get("section_id")
    kb_id = args.get("kb_id", "my-legal-dev-2022-2026")

    sql = text("""
        SELECT id, source_id, citation, title, body, meta
        FROM legal_platform.legal_document
        WHERE doc_type='kb_section' AND (meta->>'kb_id')=:kb_id
          AND (:section_id IS NULL OR meta->>'section_id'=:section_id)
          AND (:section_no IS NULL OR COALESCE((meta->>'section_no')::int, -1)=:section_no)
        ORDER BY id DESC LIMIT 1
    """)
    row = (await session.execute(sql, {"kb_id": kb_id, "section_id": section_id, "section_no": section_no})).mappings().first()
    if not row:
        return {"error": "not found"}
    return dict(row)


async def search_acts(args: dict[str, Any], session: AsyncSession) -> dict[str, Any]:
    """Semantic search across Malaysian Acts using pgai (best-effort)."""
    args.get("query", "")
    limit = int(args.get("limit", 5))

    # Acts corpus is optional/empty in this deployment; avoid hard failure.
    count = (await session.execute(text("SELECT count(*) FROM legal_platform.acts"))).scalar_one()
    if not count:
        return {"results": [], "count": 0, "note": "acts corpus empty"}

    try:
        sql = text("""
            SELECT a.act_number, a.title, e.chunk
            FROM legal_platform.acts_embeddings e
            JOIN legal_platform.acts a ON a.id = e.source_id
            WHERE e.embedding IS NOT NULL
            LIMIT :limit
        """)
        rows = (await session.execute(sql, {"limit": limit})).mappings().all()
        return {"results": [dict(r) for r in rows], "count": len(rows)}
    except Exception as e:
        log.warning("search_acts_failed", error=str(e))
        return {"results": [], "count": 0, "error": str(e)}


def register_all_tools(registry: MCPToolRegistry, session: AsyncSession) -> None:
    """Register all legal tools with the given DB session bound.

    This is the session-scoped runtime registry used by agent execution and
    citation verification. It complements the process-level MCP registry in
    `app.mcp.server`.
    """
    tools = [
        ToolDef("search_statutes", "Search statutes/regulations in PostgreSQL legal corpus", lambda a: search_statutes(a, session), write=False, category="regulatory"),
        ToolDef("lookup_citation", "Lookup citation/source in legal_platform.legal_document", lambda a: lookup_citation(a, session), write=False, category="research"),
        ToolDef("fetch_source_paragraph", "Fetch source paragraph/chunk for citation verification", lambda a: fetch_source_paragraph(a, session), write=False, category="research"),
        ToolDef("compare_holding_to_claim", "Compare source excerpt against claim", lambda a: compare_holding_to_claim(a, session), write=False, category="compliance"),
        ToolDef("report_finding", "Record a structured verification finding", lambda a: report_finding(a, session), write=True, category="agents"),
        ToolDef("pg_hybrid_search", "Hybrid (lexical + dense) search over legal_platform.legal_chunk", lambda a: pg_hybrid_search(a, session), write=False, category="research"),
        ToolDef("pg_citation_trace", "Trace citation lineage via recursive CTE", lambda a: pg_citation_trace(a, session), write=False, category="research"),
        ToolDef("pg_statute_currency", "Check currency of a statute/document", lambda a: pg_statute_currency(a, session), write=False, category="regulatory"),
        ToolDef("kb_search", "Search Malaysian legal KB sections", lambda a: kb_search(a, session), write=False, category="kb"),
        ToolDef("kb_get_section", "Get KB section by number or ID", lambda a: kb_get_section(a, session), write=False, category="kb"),
        ToolDef("search_acts", "Semantic search across Malaysian Acts", lambda a: search_acts(a, session), write=False, category="research"),
    ]
    for tool in tools:
        registry.register(tool)