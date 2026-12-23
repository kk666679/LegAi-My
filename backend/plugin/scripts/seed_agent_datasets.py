from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from typing import Any

from sqlalchemy import text

from app.core.db import SessionLocal

DATASETS_DIR = Path("app/agents/datasets")
SEED_FILES = sorted(DATASETS_DIR.glob("[0-9][0-9]_*.txt")) + sorted(DATASETS_DIR.glob("sample-contracts.txt"))
USE_CASE_FILES = sorted(DATASETS_DIR.glob("use-cases*.json"))
EVAL_FILES = [DATASETS_DIR / "gold_eval_dataset.json", DATASETS_DIR / "adversarial_test_vectors.json"]

MAX_CHUNK_CHARS = 1800
OVERLAP = 150


def chunk_text(text_body: str) -> list[dict[str, Any]]:
    paragraphs = [p.strip() for p in text_body.split("\n\n") if p.strip()]
    chunks: list[dict[str, Any]] = []
    current = ""
    start = 0
    for i, para in enumerate(paragraphs):
        if len(current) + len(para) + 2 > MAX_CHUNK_CHARS and current:
            chunks.append({"content": current.strip(), "paragraph_start": start, "paragraph_end": i - 1})
            tail = current[-OVERLAP:] if len(current) > OVERLAP else current
            current = tail + "\n\n" + para
            start = i
        else:
            current = f"{current}\n\n{para}" if current else para
    if current.strip():
        chunks.append({"content": current.strip(), "paragraph_start": start, "paragraph_end": max(len(paragraphs) - 1, 0)})
    return chunks or [{"content": text_body[:MAX_CHUNK_CHARS], "paragraph_start": 0, "paragraph_end": 0}]


def doc_from_seed(path: Path) -> dict[str, Any]:
    body = path.read_text(encoding="utf-8", errors="ignore").strip()
    name = path.stem
    # infer domain from filename like 01_contracts_seed
    parts = name.split("_", 1)
    domain = parts[1].replace("_seed", "").replace("_", " ") if len(parts) > 1 else name
    title = f"Dataset Seed: {domain.title()}"
    source_id = f"dataset:seed:{name}"
    return {
        "source_id": source_id,
        "title": title,
        "body": body,
        "doc_type": "kb_section",
        "jurisdiction": "MY",
        "legal_system": "mixed",
        "language": "en",
        "privilege": "public",
        "citation": f"Dataset/{name}",
        "meta": {
            "dataset_kind": "seed_corpus",
            "domain": domain,
            "filename": path.name,
            "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
            "verification_status": "draft_unverified",
            "draft_only": True,
        },
    }


def doc_from_use_cases(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data if isinstance(data, list) else data.get("cases", [])
    lines = [f"# {path.stem}", ""]
    for it in items:
        lines.append(f"## {it.get('id','')}: {it.get('title','')}")
        for k in ("scenario", "question", "application_of_law", "outcome", "jurisdiction", "statute_ref", "source_case", "language"):
            if it.get(k):
                lines.append(f"- {k}: {it[k]}")
        lines.append("")
    body = "\n".join(lines).strip()
    name = path.stem
    source_id = f"dataset:use_cases:{name}"
    return {
        "source_id": source_id,
        "title": f"Dataset Use Cases: {name}",
        "body": body,
        "doc_type": "kb_section",
        "jurisdiction": "MY",
        "legal_system": "mixed",
        "language": "en",
        "privilege": "public",
        "citation": f"Dataset/{name}",
        "meta": {
            "dataset_kind": "use_cases",
            "filename": path.name,
            "count": len(items),
            "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
            "verification_status": "draft_unverified",
            "draft_only": True,
        },
    }


def doc_from_eval(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = data if isinstance(data, list) else data.get("cases", [])
    lines = [f"# {path.stem}", ""]
    for it in items:
        lines.append(f"## {it.get('id','')}")
        for k, v in it.items():
            if k == "id":
                continue
            lines.append(f"- {k}: {json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v}")
        lines.append("")
    body = "\n".join(lines).strip()
    name = path.stem
    source_id = f"dataset:eval:{name}"
    kind = "adversarial" if "adversarial" in name else "gold_eval"
    return {
        "source_id": source_id,
        "title": f"Dataset Eval: {name}",
        "body": body,
        "doc_type": "kb_section",
        "jurisdiction": "MY",
        "legal_system": "mixed",
        "language": "en",
        "privilege": "public",
        "citation": f"Dataset/{name}",
        "meta": {
            "dataset_kind": kind,
            "filename": path.name,
            "count": len(items),
            "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
            "verification_status": "draft_unverified",
            "draft_only": True,
        },
    }


async def upsert_doc(session, matter_id: str, doc: dict[str, Any]) -> dict[str, Any]:
    meta_json = json.dumps(doc["meta"], ensure_ascii=False)
    r = await session.execute(
        text(
            """
            INSERT INTO legal_platform.legal_document
              (matter_id, doc_type, jurisdiction, legal_system, language, in_force, privilege, source_id, citation, title, body, meta)
            VALUES
              (CAST(:matter_id AS uuid), :doc_type, :jurisdiction, :legal_system, :language, true, :privilege, :source_id, :citation, :title, :body, CAST(:meta AS jsonb))
            ON CONFLICT (matter_id, source_id) DO UPDATE SET
              title=EXCLUDED.title, body=EXCLUDED.body, meta=EXCLUDED.meta, citation=EXCLUDED.citation,
              doc_type=EXCLUDED.doc_type, jurisdiction=EXCLUDED.jurisdiction, legal_system=EXCLUDED.legal_system,
              language=EXCLUDED.language, privilege=EXCLUDED.privilege, in_force=EXCLUDED.in_force, updated_at=now()
            RETURNING id
            """
        ),
        {**doc, "matter_id": matter_id, "meta": meta_json},
    )
    doc_id = int(r.scalar_one())
    await session.execute(
        text("DELETE FROM legal_platform.legal_chunk WHERE document_id=:doc_id AND matter_id=CAST(:matter_id AS uuid)"),
        {"doc_id": doc_id, "matter_id": matter_id},
    )
    chunks = chunk_text(doc["body"])
    for idx, ch in enumerate(chunks):
        await session.execute(
            text(
                """
                INSERT INTO legal_platform.legal_chunk
                  (document_id, matter_id, jurisdiction, legal_system, language, in_force, privilege,
                   chunk_index, paragraph_ref, content, meta)
                VALUES
                  (:document_id, CAST(:matter_id AS uuid), :jurisdiction, :legal_system, :language, true, :privilege,
                   :chunk_index, :paragraph_ref, :content, CAST(:meta AS jsonb))
                """
            ),
            {
                "document_id": doc_id,
                "matter_id": matter_id,
                "jurisdiction": doc["jurisdiction"],
                "legal_system": doc["legal_system"],
                "language": doc["language"],
                "privilege": doc["privilege"],
                "chunk_index": idx,
                "paragraph_ref": f"{ch['paragraph_start']}-{ch['paragraph_end']}",
                "content": ch["content"],
                "meta": json.dumps({"dataset_kind": doc["meta"].get("dataset_kind"), "source_id": doc["source_id"]}),
            },
        )
    return {"source_id": doc["source_id"], "document_id": doc_id, "chunks": len(chunks)}


async def ensure_pgai_vectorizer(session) -> dict[str, Any]:
    # Check existing vectorizer on legal_chunk
    exists = (await session.execute(text("""
        SELECT id, name, source_table::text
        FROM ai.vectorizer
        WHERE source_schema = 'legal_platform' AND source_table = 'legal_chunk'
    """))).mappings().all()
    if exists:
        return {"status": "exists", "vectorizers": [dict(r) for r in exists]}
    # Try to create; will require embedding provider reachable at worker time, but config creation is additive.
    try:
        await session.execute(text("""
            SELECT ai.create_vectorizer(
              'legal_platform.legal_chunk'::regclass,
              loading    => ai.loading_column(column_name => 'content'),
              embedding  => ai.embedding_ollama('bge-m3', 1024, base_url => 'http://localhost:11434'),
              chunking   => ai.chunking_none(),
              formatting => ai.formatting_python_template('Jurisdiction: $jurisdiction\nLanguage: $language\nPrivilege: $privilege\n\n$chunk'),
              indexing   => ai.indexing_none(),
              grant_to   => ai.grant_to('public')
            )
        """))
        return {"status": "created"}
    except Exception as e:
        await session.rollback()
        return {"status": "skipped", "reason": str(e)[:500]}


async def main() -> int:
    parser = argparse.ArgumentParser(description="Seed app/agents/datasets into legal_platform and configure pgai vectorizer.")
    parser.add_argument("--matter-id", default="0cea73e6-4edd-5b17-8f2c-c365667d04ce")
    parser.add_argument("--skip-pgai", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    docs: list[dict[str, Any]] = []
    for p in SEED_FILES:
        if p.exists():
            docs.append(doc_from_seed(p))
    for p in USE_CASE_FILES:
        if p.exists():
            docs.append(doc_from_use_cases(p))
    for p in EVAL_FILES:
        if p.exists():
            docs.append(doc_from_eval(p))

    report: dict[str, Any] = {"matter_id": args.matter_id, "docs": [], "pgai": None}
    async with SessionLocal() as session:
        async with session.begin():
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": args.matter_id})
            if args.dry_run:
                for d in docs:
                    report["docs"].append({"source_id": d["source_id"], "chunks": len(chunk_text(d["body"])), "dry_run": True})
            else:
                for d in docs:
                    report["docs"].append(await upsert_doc(session, args.matter_id, d))

        if not args.skip_pgai and not args.dry_run:
            # vectorizer DDL may need its own transaction
            try:
                async with session.begin():
                    report["pgai"] = await ensure_pgai_vectorizer(session)
            except Exception as e:
                try:
                    await session.rollback()
                except Exception:
                    pass
                report["pgai"] = {"status": "error", "reason": str(e)[:500]}

    report["totals"] = {
        "documents": len(report["docs"]),
        "chunks": sum(int(d.get("chunks", 0)) for d in report["docs"]),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
