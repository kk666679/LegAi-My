from __future__ import annotations

import json
from typing import Any

from app.mcp.legal_db_server import db_server
from app.mcp.registry import MCPToolRegistry, ToolDef


def _envelope(
    tool: str,
    data: Any,
    verification_status: str = "draft_unverified",
    citations: list[dict[str, Any]] | None = None,
    audit_ref: str | None = None,
) -> dict[str, Any]:
    return {
        "tool": tool,
        "draft_only": True,
        "verification_status": verification_status,
        "citations": citations or [],
        "audit_ref": audit_ref,
        "data": data,
    }



# ---------------------------------------------------------------------------
# Acts tools
# ---------------------------------------------------------------------------


async def search_acts(query: str, limit: int = 5) -> str:
    """Semantic search across Malaysian Acts using pgai (text-embedding-3-small)."""
    results = await db_server.search_semantic(query, limit)
    formatted = [
        {"act_number": r[0], "title": r[1], "snippet": r[2], "similarity": float(r[3])}
        for r in results
    ]
    return json.dumps(formatted, indent=2)


async def get_act_text(act_number: int) -> str:
    """Get full text of an Act by act number."""
    result = await db_server.get_act_text(act_number)
    if not result:
        return json.dumps({"error": f"Act {act_number} not found."})
    return json.dumps({"title": result[0], "text": result[1], "url": result[2]}, indent=2)


async def list_acts() -> str:
    """List all available Acts in the KB."""
    results = await db_server.list_acts()
    return json.dumps([{"act_number": r[0], "title": r[1]} for r in results], indent=2)


# ---------------------------------------------------------------------------
# KB section tools (Malaysian Legal Developments 2022-2026)
# ---------------------------------------------------------------------------


async def kb_list_sections(kb_id: str = "my-legal-dev-2022-2026", jurisdiction: str = "MY", theme: str | None = None, tag: str | None = None) -> dict:
    """List Malaysian legal KB sections. Draft-only, verification-aware."""
    data = await db_server.list_kb_sections(kb_id=kb_id, jurisdiction=jurisdiction, theme=theme, tag=tag)
    return _envelope("kb_list_sections", data)


async def kb_get_section(section_no: int | None = None, section_id: str | None = None, kb_id: str = "my-legal-dev-2022-2026") -> dict:
    """Get one Malaysian legal KB section by number or id."""
    row = await db_server.get_kb_section(section_no=section_no, section_id=section_id, kb_id=kb_id)
    if not row:
        return _envelope("kb_get_section", None, verification_status="rejected")
    meta = row.get("meta") or {}
    return _envelope(
        "kb_get_section",
        row,
        verification_status=meta.get("verification_status", "draft_unverified"),
        citations=[{"source_id": row.get("source_id"), "citation": row.get("citation"), "verification_status": meta.get("verification_status", "draft_unverified")}],
    )


async def kb_search(query: str, kb_id: str = "my-legal-dev-2022-2026", jurisdiction: str = "MY", section_id: str | None = None, theme: str | None = None, tag: str | None = None, verified_only: bool = False, limit: int = 10) -> dict:
    """Hybrid lexical KB search in PostgreSQL. Draft-only, verification-aware."""
    data = await db_server.search_kb(query=query, kb_id=kb_id, jurisdiction=jurisdiction, section_id=section_id, theme=theme, tag=tag, verified_only=verified_only, limit=limit)
    status = "verified" if data and all(d.get("verification_status") == "verified" for d in data) else "draft_unverified"
    citations = [{"source_id": d.get("source_id"), "citation": d.get("citation"), "verification_status": d.get("verification_status")} for d in data]
    return _envelope("kb_search", data, verification_status=status, citations=citations)


async def kb_check_hitl(domain: str, action: str) -> dict:
    """Check human-in-the-loop requirement by domain/action. Fail-closed baseline."""
    domain_l = domain.lower().strip()
    action_l = action.lower().strip()
    rules = [
        {"domain": "cybersecurity", "action": "automated_block", "requires_human": True, "basis": "Cyber Security Act 2024 s 27A (draft-unverified)", "control": "Human review within 4 hours"},
        {"domain": "legal", "action": "client_advice", "requires_human": True, "basis": "LPA 1976; Digital Practice Rules 2025 (draft-unverified)", "control": "Qualified lawyer review and sign-off"},
        {"domain": "judiciary", "action": "sentencing", "requires_human": True, "basis": "PD 1/2025; PD 3/2025 (draft-unverified)", "control": "Judge final decision; AI non-binding"},
        {"domain": "esg", "action": "report_certification", "requires_human": True, "basis": "ESG Regulations 2025 Reg 18 (draft-unverified)", "control": "Director certification"},
    ]
    matches = [r for r in rules if (domain_l in r["domain"] or r["domain"] in domain_l) and (action_l in r["action"] or r["action"] in action_l)]
    if not matches:
        matches = [{"domain": domain_l, "action": action_l, "requires_human": True, "basis": "Fail-closed default", "control": "Require human review before substantive/legal effect"}]
    return _envelope("kb_check_hitl", {"matches": matches})


async def kb_ingest(content: str, kb_id: str = "my-legal-dev-2022-2026", actor_id: str = "", human_approval_token: str = "", matter_id: str = "00000000-0000-0000-0000-000000000000") -> dict:
    """Stage/ingest KB markdown into legal_platform.legal_document as draft_unverified. HITL-gated."""
    if not actor_id:
        return _envelope("kb_ingest", {"error": "actor_id required"}, verification_status="rejected")
    if not human_approval_token:
        return _envelope("kb_ingest", {"error": "human_approval_token required for write tool"}, verification_status="rejected")
    if len(content) < 20:
        return _envelope("kb_ingest", {"error": "content too short"}, verification_status="rejected")

    from sqlalchemy import text

    from app.core.db import get_sessionmaker
    from app.services.kb import parse_kb_with_frontmatter, section_to_legal_document

    frontmatter, sections = parse_kb_with_frontmatter(content, kb_id=kb_id)
    sessionmaker = get_sessionmaker()
    staged = 0
    async with sessionmaker() as session:
        async with session.begin():
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": matter_id})
            for section in sections:
                doc = section_to_legal_document(kb_id, section, frontmatter)
                await session.execute(
                    text(
                        """
                        INSERT INTO legal_platform.legal_document
                          (matter_id, doc_type, jurisdiction, legal_system, language, in_force, privilege, source_id, citation, title, body, meta)
                        VALUES
                          (CAST(:matter_id AS uuid), :doc_type, :jurisdiction, :legal_system, :language, :in_force, :privilege, :source_id, :citation, :title, :body, CAST(:meta AS jsonb))
                        ON CONFLICT (matter_id, source_id) DO UPDATE SET
                          title=EXCLUDED.title, body=EXCLUDED.body, meta=EXCLUDED.meta, citation=EXCLUDED.citation, updated_at=now()
                        """
                    ),
                    {
                        "matter_id": matter_id,
                        "doc_type": doc["doc_type"],
                        "jurisdiction": doc["jurisdiction"],
                        "legal_system": doc["legal_system"],
                        "language": doc["language"],
                        "in_force": doc["in_force"],
                        "privilege": doc["privilege"],
                        "source_id": doc["source_id"],
                        "citation": doc["citation"],
                        "title": doc["title"],
                        "body": doc["body"],
                        "meta": __import__("json").dumps(doc["meta"]),
                    },
                )
                staged += 1
            await session.commit()

    return _envelope("kb_ingest", {"kb_id": kb_id, "staged_sections": staged, "requires_review": True, "frontmatter": frontmatter})


async def kb_mark_verified(target_type: str, target_id: str, status: str, reviewer_id: str, evidence_uri: str = "", note: str = "") -> dict:
    """Human verification decision for KB content. HITL-gated: requires reviewer_id."""
    if not reviewer_id:
        return _envelope("kb_mark_verified", {"error": "reviewer_id required"}, verification_status="rejected")
    if status not in {"verified", "rejected"}:
        return _envelope("kb_mark_verified", {"error": "status must be 'verified' or 'rejected'"}, verification_status="rejected")

    from sqlalchemy import text

    from app.core.db import get_sessionmaker

    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session:
        async with session.begin():
            if target_type == "section":
                await session.execute(
                    text(
                        """
                        UPDATE legal_platform.legal_document
                        SET meta = jsonb_set(meta, '{verification_status}', to_jsonb(:status::text)),
                            updated_at = now()
                        WHERE source_id = :target_id OR meta->>'section_id' = :target_id
                        """
                    ),
                    {"status": status, "target_id": target_id},
                )
            await session.commit()

    # Best-effort audit
    try:
        from app.services.audit import append_audit_event
        async with sessionmaker() as session:
            await append_audit_event(
                session,
                event_type="kb_mark_verified",
                actor_id=reviewer_id,
                matter_id=None,
                run_id=None,
                payload={"target_type": target_type, "target_id": target_id, "status": status, "evidence_uri": evidence_uri, "note": note},
            )
            await session.commit()
    except Exception:
        pass

    return _envelope("kb_mark_verified", {"target_type": target_type, "target_id": target_id, "status": status, "reviewer_id": reviewer_id})


async def kb_verify_citation(citation: str, claim: str = "") -> dict:
    """Fail-closed citation verification against PostgreSQL corpus."""
    # Reuse the in-process registry version logic by querying directly
    sessionmaker = None
    try:
        from app.core.db import get_sessionmaker
        sessionmaker = get_sessionmaker()
    except Exception:
        pass

    if sessionmaker is None:
        return _envelope("kb_verify_citation", {"error": "DB unavailable"}, verification_status="rejected")

    from sqlalchemy import text
    async with sessionmaker() as session:
        result = await session.execute(
            text("SELECT id, source_id, citation, title, in_force, privilege, left(body, 800) AS excerpt, meta FROM legal_platform.legal_document WHERE citation=:citation OR source_id=:citation ORDER BY id DESC LIMIT 5"),
            {"citation": citation},
        )
        rows = result.mappings().all()
        exists = len(rows) > 0
        top = dict(rows[0]) if exists else None
        excerpt = (top or {}).get("excerpt", "")
        overlap = len(set(claim.lower().split()) & set(excerpt.lower().split())) if claim and excerpt else 0
        on_point = bool(claim) and overlap >= 3
        status = "verified" if exists and (not claim or on_point) else "draft_unverified"
        data = {
            "citation": citation,
            "claim": claim or None,
            "exists": exists,
            "on_point": on_point if claim else None,
            "in_force": (top or {}).get("in_force"),
            "verification_status": status,
            "source_excerpt": excerpt[:500] if excerpt else None,
            "matches": [dict(r) for r in rows],
            "draft_only": True,
        }
        citations = [{"citation": citation, "source_id": (top or {}).get("source_id"), "verification_status": status}] if exists else []
        return _envelope("kb_verify_citation", data, verification_status=status, citations=citations)


# ---------------------------------------------------------------------------
# Registration helpers
# ---------------------------------------------------------------------------

def register_kb_fastmcp(mcp_server: Any) -> None:
    """Register KB/Acts tools on a FastMCP server instance."""
    existing = set()
    try:
        existing = set(getattr(getattr(mcp_server, "_tool_manager", None), "_tools", {}).keys())
    except Exception:
        pass
    for fn in [
        search_acts, get_act_text, list_acts,
        kb_list_sections, kb_get_section, kb_search, kb_check_hitl,
        kb_ingest, kb_mark_verified, kb_verify_citation,
    ]:
        name = getattr(fn, "__name__", "")
        if name and name in existing:
            continue
        try:
            mcp_server.tool()(fn)
        except Exception:
            # Ignore duplicate registration across import paths.
            pass


async def _call(fn, args: dict[str, Any]):
    # registry passes dict; FastMCP passes kwargs via adapter/wrapper.
    return await fn(**args)


def register_kb_tools(registry: MCPToolRegistry) -> None:
    """Register KB/Acts tools in the in-process MCPToolRegistry."""
    defs = [
        ToolDef("kb.list_sections", "List Malaysian legal KB sections.", lambda a: _call(kb_list_sections, a), category="kb"),
        ToolDef("kb.get_section", "Get one Malaysian legal KB section.", lambda a: _call(kb_get_section, a), category="kb"),
        ToolDef("kb.search", "Search Malaysian legal KB sections.", lambda a: _call(kb_search, a), category="kb"),
        ToolDef("kb.check_hitl", "Fail-closed HITL requirement check.", lambda a: _call(kb_check_hitl, a), category="compliance"),
        ToolDef("kb.ingest", "Ingest/stage KB markdown (HITL-gated).", lambda a: _call(kb_ingest, a), category="kb", write=True, requires_matter=True, matter_write=True),
        ToolDef("kb.mark_verified", "Mark KB target as verified/rejected (HITL-gated).", lambda a: _call(kb_mark_verified, a), category="kb", write=True),
        ToolDef("kb.verify_citation", "Verify citation against KB/corpus (fail-closed).", lambda a: _call(kb_verify_citation, a), category="kb"),
        ToolDef("acts.search", "Semantic search across Malaysian Acts.", lambda a: _call(search_acts, a), category="research"),
        ToolDef("acts.get_text", "Get Act text by number.", lambda a: _call(get_act_text, a), category="research"),
        ToolDef("acts.list", "List available Acts.", lambda a: _call(list_acts, a), category="research"),
    ]
    for d in defs:
        registry.register(d)
