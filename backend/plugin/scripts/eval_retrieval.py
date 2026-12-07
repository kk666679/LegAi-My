import asyncio
import json
import math
from pathlib import Path

from sqlalchemy import text

from app.core.db import get_sessionmaker
from app.services.retrieval import RetrievalService, expand_query

GOLDEN = Path(__file__).resolve().parents[1] / "tests" / "data" / "retrieval_golden.json"
MATTER_ID = "0cea73e6-4edd-5b17-8f2c-c365667d04ce"


def dcg(rels):
    return sum((rel / math.log2(i + 2)) for i, rel in enumerate(rels))


def ndcg_at_k(returned, relevant, k):
    rel_set = set(relevant)
    rels = [1 if r in rel_set else 0 for r in returned[:k]]
    ideal = [1] * min(len(rel_set), k) + [0] * max(0, k - len(rel_set))
    idcg = dcg(ideal)
    val = dcg(rels) / idcg if idcg > 0 else 0.0
    return min(val, 1.0)


def recall_at_k(returned, relevant, k):
    if not relevant:
        return 0.0
    return len(set(returned[:k]) & set(relevant)) / len(set(relevant))


def precision_at_k(returned, relevant, k):
    if k <= 0:
        return 0.0
    if not relevant:
        # Negative query: precision is 1.0 if no results returned (no false positives)
        return 1.0 if len(returned[:k]) == 0 else 0.0
    return len(set(returned[:k]) & set(relevant)) / min(k, len(returned[:k])) if returned[:k] else 0.0


def mrr(returned, relevant):
    rel_set = set(relevant)
    for i, r in enumerate(returned, start=1):
        if r in rel_set:
            return 1.0 / i
    return 0.0


async def resolve_relevant(session, title_contains_list):
    ids = []
    for tc in title_contains_list:
        r = await session.execute(
            text("SELECT source_id FROM legal_platform.legal_document WHERE title ILIKE :p ORDER BY id"),
            {"p": f"%{tc}%"},
        )
        for row in r.scalars().all():
            if row not in ids:
                ids.append(row)
    return ids


async def run_variant(svc, query, matter_id, variant):
    if variant == "lexical_original":
        rows = await svc._lexical_only(query, None, None, False, 10)
    elif variant == "lexical_expanded":
        rows = await svc._lexical_only(expand_query(query), None, None, False, 10)
    elif variant == "hybrid":
        rows = await svc.hybrid_search(query=query, matter_id=matter_id, limit=10)
    else:
        raise ValueError(variant)
    seen = set()
    out = []
    for r in rows:
        sid = r.get("source_id")
        if sid and sid not in seen:
            seen.add(sid)
            out.append(sid)
    return out


async def main():
    golden_path = GOLDEN
    raw = json.loads(golden_path.read_text(encoding="utf-8"))
    # Support both list format and {"queries": [...]} format
    if isinstance(raw, list):
        golden = raw
    elif isinstance(raw, dict) and "queries" in raw:
        golden = raw["queries"]
    else:
        golden = [raw]

    sm = get_sessionmaker()
    variants = ["lexical_original", "lexical_expanded", "hybrid"]
    agg = {v: {"recall@5": [], "recall@10": [], "mrr": [], "ndcg@10": [], "precision@5": [], "precision@10": []} for v in variants}
    per_query = []

    async with sm() as session:
        svc = RetrievalService(session)
        for entry in golden:
            relevant = entry.get("relevant", [])
            # If relevant contains titles, resolve; otherwise use directly
            if relevant and not all(isinstance(r, str) and r.startswith("kb:") for r in relevant):
                relevant = await resolve_relevant(session, relevant)
            qres = {"id": entry["id"], "query": entry["query"], "category": entry.get("category", "unknown"), "language": entry.get("language", "en"), "relevant": relevant, "variants": {}}
            for v in variants:
                returned = await run_variant(svc, entry["query"], MATTER_ID, v)
                metrics = {
                    "recall@5": recall_at_k(returned, relevant, 5),
                    "recall@10": recall_at_k(returned, relevant, 10),
                    "precision@5": precision_at_k(returned, relevant, 5),
                    "precision@10": precision_at_k(returned, relevant, 10),
                    "mrr": mrr(returned, relevant),
                    "ndcg@10": ndcg_at_k(returned, relevant, 10),
                    "returned": returned,
                }
                qres["variants"][v] = metrics
                for m in ("recall@5", "recall@10", "mrr", "ndcg@10", "precision@5", "precision@10"):
                    agg[v][m].append(metrics[m])
            per_query.append(qres)

    summary = {}
    for v in variants:
        summary[v] = {m: (sum(agg[v][m]) / len(agg[v][m]) if agg[v][m] else 0.0) for m in agg[v]}

    # Category breakdown
    by_category = {}
    for q in per_query:
        cat = q.get("category", "unknown")
        by_category.setdefault(cat, {v: {"count": 0} for v in variants})
        for v in variants:
            by_category[cat][v]["count"] += 1
            by_category[cat][v].setdefault("recall@5", []).append(q["variants"][v]["recall@5"])

    report = {
        "note": "Expanded eval set. Negative queries (relevant=[]) use precision@k=1.0 when no results returned. Dense/hybrid path requires live embeddings.",
        "total_queries": len(golden),
        "summary": summary,
        "per_query": per_query,
    }
    out = Path(__file__).resolve().parents[1] / "docs" / "eval" / "retrieval_eval_report.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== Retrieval Evaluation Summary ===")
    print(f"Queries: {len(golden)}")
    for v in variants:
        print(v, {k: round(val, 4) for k, val in summary[v].items()})
    print(f"Report: {out}")


if __name__ == "__main__":
    asyncio.run(main())
