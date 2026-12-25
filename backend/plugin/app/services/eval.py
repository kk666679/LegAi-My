from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from app.core.logging import get_logger
from app.services.retrieval import RetrievalService

log = get_logger(__name__)


class RetrievalEvaluator:
    def __init__(self, dataset_path: str | None = None):
        self.dataset_path = dataset_path or "app/agents/datasets/gold_eval_dataset.json"
        self.dataset = self._load_dataset()

    def _load_dataset(self) -> list[dict[str, Any]]:
        path = Path(self.dataset_path)
        if not path.exists():
            log.warning("eval_dataset_not_found", path=str(path))
            return []
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data.get("cases", data.get("queries", []))
        return data

    def _recall_at_k(self, retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
        if not relevant_ids:
            return 0.0
        retrieved_k = set(retrieved_ids[:k])
        return len(retrieved_k & relevant_ids) / len(relevant_ids)

    def _mrr(self, retrieved_ids: list[str], relevant_ids: set[str]) -> float:
        for i, rid in enumerate(retrieved_ids, start=1):
            if rid in relevant_ids:
                return 1.0 / i
        return 0.0

    def _ndcg_at_k(self, retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float:
        dcg = 0.0
        for i, rid in enumerate(retrieved_ids[:k], start=1):
            if rid in relevant_ids:
                dcg += 1.0 / math.log2(i + 1)
        ideal_hits = min(len(relevant_ids), k)
        idcg = sum(1.0 / math.log2(i + 1) for i in range(1, ideal_hits + 1))
        return dcg / idcg if idcg > 0 else 0.0

    def _source_coverage(self, retrieved: list[dict], expected_sources: set[str]) -> float:
        if not expected_sources:
            return 1.0
        retrieved_sources = {r.get("source_id") for r in retrieved if r.get("source_id")}
        return len(retrieved_sources & expected_sources) / len(expected_sources)

    def _jurisdiction_correct(self, retrieved: list[dict], expected_jurisdiction: str | None) -> bool:
        if not expected_jurisdiction:
            return True
        return all(r.get("jurisdiction") == expected_jurisdiction for r in retrieved if r.get("jurisdiction"))

    async def evaluate_case(self, case: dict[str, Any], retrieval_service: RetrievalService) -> dict[str, Any]:
        query = case.get("query", case.get("question", ""))
        matter_id = case.get("matter_id", "00000000-0000-0000-0000-000000000000")
        expected_sources = set(case.get("expected_sources", case.get("relevant_sources", [])))
        expected_jurisdiction = case.get("jurisdiction", case.get("expected_jurisdiction"))
        relevant_ids = set(case.get("relevant_chunk_ids", case.get("relevant_ids", [])))

        retrieved = await retrieval_service.hybrid_search(
            query=query,
            matter_id=matter_id,
            jurisdiction=expected_jurisdiction,
            limit=10,
        )

        retrieved_ids = [str(r.get("id", r.get("chunk_id", ""))) for r in retrieved]

        return {
            "case_id": case.get("id", case.get("case_id")),
            "query": query,
            "recall_at_5": self._recall_at_k(retrieved_ids, relevant_ids, 5),
            "recall_at_10": self._recall_at_k(retrieved_ids, relevant_ids, 10),
            "mrr": self._mrr(retrieved_ids, relevant_ids),
            "ndcg_at_10": self._ndcg_at_k(retrieved_ids, relevant_ids, 10),
            "source_coverage": self._source_coverage(retrieved, expected_sources),
            "jurisdiction_correct": self._jurisdiction_correct(retrieved, expected_jurisdiction),
            "num_retrieved": len(retrieved),
        }

    async def run_evaluation(self, retrieval_service: RetrievalService) -> dict[str, Any]:
        results = []
        for case in self.dataset:
            try:
                result = await self.evaluate_case(case, retrieval_service)
                results.append(result)
            except Exception as e:
                log.exception("eval_case_failed", case_id=case.get("id"))
                results.append({"case_id": case.get("id"), "error": str(e)})

        if not results:
            return {"error": "No cases evaluated", "num_cases": 0}

        valid = [r for r in results if "error" not in r]
        if not valid:
            return {"num_cases": len(results), "errors": [r.get("error") for r in results]}

        avg_recall_5 = sum(r["recall_at_5"] for r in valid) / len(valid)
        avg_recall_10 = sum(r["recall_at_10"] for r in valid) / len(valid)
        avg_mrr = sum(r["mrr"] for r in valid) / len(valid)
        avg_ndcg = sum(r["ndcg_at_10"] for r in valid) / len(valid)
        avg_source_cov = sum(r["source_coverage"] for r in valid) / len(valid)
        jur_correct = sum(1 for r in valid if r["jurisdiction_correct"]) / len(valid)

        return {
            "num_cases": len(results),
            "num_valid": len(valid),
            "num_errors": len(results) - len(valid),
            "metrics": {
                "recall_at_5": round(avg_recall_5, 4),
                "recall_at_10": round(avg_recall_10, 4),
                "mrr": round(avg_mrr, 4),
                "ndcg_at_10": round(avg_ndcg, 4),
                "source_coverage": round(avg_source_cov, 4),
                "jurisdiction_correctness": round(jur_correct, 4),
            },
            "per_case": results,
        }

    def save_report(self, results: dict[str, Any], output_path: str = "docs/implementation/eval-report.json"):
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, default=str)
        log.info("eval_report_saved", path=str(path))
