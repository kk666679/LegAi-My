from __future__ import annotations

from typing import Any

from sqlalchemy import text

from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.core.logging import get_logger

log = get_logger(__name__)
settings = get_settings()

try:
    import psycopg  # type: ignore[import-not-found]
except Exception:  # pragma: no cover - optional in environments without libpq/binary
    psycopg = None  # type: ignore[assignment]


class LegalDBServer:
    """PostgreSQL + pgai legal database access layer."""

    def __init__(self):
        self.conn_string = settings.database_url_sync.replace("postgresql+psycopg://", "postgresql://")
        self.embedding_model = settings.embedding_model
        self.ollama_host = settings.ollama_host

    def _require_psycopg(self) -> Any:
        if psycopg is None:
            raise RuntimeError("psycopg/libpq is not available in this environment")
        return psycopg

    async def search_semantic(self, query: str, limit: int = 5) -> list[tuple[Any, ...]]:
        """Semantic search across Acts using pgai ollama_embed (bge-m3, 1024-dim)."""
        pg = self._require_psycopg()
        async with await pg.AsyncConnection.connect(self.conn_string) as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    SELECT a.act_number, a.title, e.chunk,
                           1 - (e.embedding <=> ai.ollama_embed(%s, %s, host => %s)) AS similarity
                    FROM legal_platform.acts_embeddings e
                    JOIN legal_platform.acts a ON a.id = e.source_id
                    ORDER BY e.embedding <=> ai.ollama_embed(%s, %s, host => %s)
                    LIMIT %s;
                    """,
                    (
                        self.embedding_model,
                        query,
                        settings.ollama_host,
                        self.embedding_model,
                        query,
                        settings.ollama_host,
                        limit,
                    ),
                )
                return await cur.fetchall()

    async def get_act_text(self, act_number: int) -> tuple[Any, ...] | None:
        pg = self._require_psycopg()
        async with await pg.AsyncConnection.connect(self.conn_string) as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "SELECT title, full_text, source_url FROM legal_platform.acts WHERE act_number = %s",
                    (act_number,),
                )
                return await cur.fetchone()

    async def list_acts(self) -> list[tuple[Any, ...]]:
        pg = self._require_psycopg()
        async with await pg.AsyncConnection.connect(self.conn_string) as conn:
            async with conn.cursor() as cur:
                await cur.execute("SELECT act_number, title FROM legal_platform.acts ORDER BY act_number")
                return await cur.fetchall()

    # --- KB section helpers (SQLAlchemy async, matter-RLS aware) ---

    async def list_kb_sections(self, kb_id: str = "my-legal-dev-2022-2026", jurisdiction: str = "MY", theme: str | None = None, tag: str | None = None) -> list[dict[str, Any]]:
        sessionmaker = get_sessionmaker()
        async with sessionmaker() as session:
            result = await session.execute(
                text(
                    """
                    SELECT source_id, citation, title, meta
                    FROM legal_platform.legal_document
                    WHERE doc_type='kb_section' AND jurisdiction=:jurisdiction
                      AND (meta->>'kb_id')=:kb_id
                      AND (:theme IS NULL OR meta->'themes' ? :theme)
                      AND (:tag IS NULL OR meta->'tags' ? :tag)
                    ORDER BY COALESCE((meta->>'section_no')::int, 9999), id
                    """
                ),
                {"kb_id": kb_id, "jurisdiction": jurisdiction, "theme": theme, "tag": tag},
            )
            rows = result.mappings().all()
            data = []
            for r in rows:
                meta = r.get("meta") or {}
                data.append({
                    "section_id": meta.get("section_id"),
                    "section_no": meta.get("section_no"),
                    "title": meta.get("title") or r.get("title"),
                    "themes": meta.get("themes", []),
                    "verification_status": meta.get("verification_status", "draft_unverified"),
                    "source_id": r.get("source_id"),
                })
            return data

    async def get_kb_section(self, section_no: int | None = None, section_id: str | None = None, kb_id: str = "my-legal-dev-2022-2026") -> dict[str, Any] | None:
        sessionmaker = get_sessionmaker()
        async with sessionmaker() as session:
            result = await session.execute(
                text(
                    """
                    SELECT id, source_id, citation, title, body, meta
                    FROM legal_platform.legal_document
                    WHERE doc_type='kb_section' AND (meta->>'kb_id')=:kb_id
                      AND (:section_id IS NULL OR meta->>'section_id'=:section_id)
                      AND (:section_no IS NULL OR COALESCE((meta->>'section_no')::int, -1)=:section_no)
                    ORDER BY id DESC LIMIT 1
                    """
                ),
                {"kb_id": kb_id, "section_id": section_id, "section_no": section_no},
            )
            row = result.mappings().first()
            if not row:
                return None
            return dict(row)

    async def search_kb(self, query: str, kb_id: str = "my-legal-dev-2022-2026", jurisdiction: str = "MY", section_id: str | None = None, theme: str | None = None, tag: str | None = None, verified_only: bool = False, limit: int = 10) -> list[dict[str, Any]]:
        sessionmaker = get_sessionmaker()
        async with sessionmaker() as session:
            result = await session.execute(
                text(
                    """
                    WITH lexical AS (
                      SELECT c.id, c.document_id, c.content, d.source_id, d.citation, d.title, d.meta,
                             ts_rank(c.search_tsv, plainto_tsquery('simple', :q)) AS lex_score
                      FROM legal_platform.legal_chunk c
                      JOIN legal_platform.legal_document d ON d.id = c.document_id
                      WHERE d.doc_type='kb_section' AND (d.meta->>'kb_id')=:kb_id AND d.jurisdiction=:jurisdiction
                        AND (:section_id IS NULL OR d.meta->>'section_id'=:section_id)
                        AND (:theme IS NULL OR d.meta->'themes' ? :theme)
                        AND (:tag IS NULL OR d.meta->'tags' ? :tag)
                        AND (:verified_only = false OR d.meta->>'verification_status'='verified')
                        AND c.search_tsv @@ plainto_tsquery('simple', :q)
                      ORDER BY lex_score DESC
                      LIMIT :limit * 4
                    )
                    SELECT *, 1.0/(60 + row_number() OVER (ORDER BY lex_score DESC)) AS rrf_score
                    FROM lexical ORDER BY rrf_score DESC LIMIT :limit
                    """
                ),
                {"q": query, "kb_id": kb_id, "jurisdiction": jurisdiction, "section_id": section_id, "theme": theme, "tag": tag, "verified_only": verified_only, "limit": limit},
            )
            rows = result.mappings().all()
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
                    "lex_score": float(r.get("lex_score") or 0),
                    "rrf_score": float(r.get("rrf_score") or 0),
                    "verification_status": meta.get("verification_status", "draft_unverified"),
                    "draft_only": True,
                })
            return data


def register_legal_db_tools(registry, session):
    """Compatibility shim: register read-only legal DB tools into MCPToolRegistry.

    Prefer `app.agents.tools.register_all_tools` for session-bound runtime tools
    and `app.mcp.server.registry` for process-level MCP tools.
    """
    from app.mcp.registry import ToolDef

    async def search_statutes(args):
        q = args.get("query", "")
        jurisdiction = args.get("jurisdiction")
        language = args.get("language")
        limit = int(args.get("limit", 10))
        from sqlalchemy import text

        sql = text(
            """
            SELECT id, source_id, citation, title, jurisdiction, language, in_force, privilege,
                   left(body, 500) AS excerpt
            FROM legal_platform.legal_document
            WHERE doc_type IN ('statute', 'regulation')
              AND (:jurisdiction IS NULL OR jurisdiction = :jurisdiction)
              AND (:language IS NULL OR language = :language)
              AND search_tsv @@ plainto_tsquery('simple', :q)
            ORDER BY ts_rank(search_tsv, plainto_tsquery('simple', :q)) DESC
            LIMIT :limit
            """
        )
        rows = (await session.execute(sql, {"q": q, "jurisdiction": jurisdiction, "language": language, "limit": limit})).mappings().all()
        return {"results": [dict(r) for r in rows]}

    async def lookup_citation(args):
        citation = args.get("citation", "")
        from sqlalchemy import text

        sql = text(
            """
            SELECT id, source_id, citation, title, jurisdiction, language, in_force, privilege,
                   left(body, 800) AS excerpt
            FROM legal_platform.legal_document
            WHERE citation = :citation OR source_id = :citation
            LIMIT 5
            """
        )
        rows = (await session.execute(sql, {"citation": citation})).mappings().all()
        return {"results": [dict(r) for r in rows], "found": len(rows) > 0}

    async def fetch_source_paragraph(args):
        doc_id = int(args["doc_id"])
        paragraph = args.get("paragraph")
        page = args.get("page")
        from sqlalchemy import text

        sql = text(
            """
            SELECT id, document_id, chunk_index, paragraph_ref, page_ref, content, jurisdiction, language, in_force, privilege
            FROM legal_platform.legal_chunk
            WHERE document_id = :doc_id
              AND (:paragraph IS NULL OR paragraph_ref = :paragraph)
              AND (:page IS NULL OR page_ref = :page)
            ORDER BY chunk_index
            LIMIT 5
            """
        )
        rows = (await session.execute(sql, {"doc_id": doc_id, "paragraph": paragraph, "page": page})).mappings().all()
        return {"results": [dict(r) for r in rows], "found": len(rows) > 0}

    async def compare_holding_to_claim(args):
        claim = (args.get("claim") or "").lower()
        excerpt = (args.get("excerpt") or "").lower()
        overlap = len(set(claim.split()) & set(excerpt.split()))
        return {"on_point": overlap >= 3, "overlap_score": overlap}

    async def report_finding(args):
        return {"recorded": True, "finding": args}

    for tool in [
        ToolDef("search_statutes", "Search statutes/regulations in PostgreSQL legal corpus", search_statutes),
        ToolDef("lookup_citation", "Lookup citation/source in legal_platform.legal_document", lookup_citation),
        ToolDef("fetch_source_paragraph", "Fetch source paragraph/chunk for citation verification", fetch_source_paragraph),
        ToolDef("compare_holding_to_claim", "Compare source excerpt against claim", compare_holding_to_claim),
        ToolDef("report_finding", "Record a structured verification finding", report_finding),
    ]:
        registry.register(tool)


db_server = LegalDBServer()
