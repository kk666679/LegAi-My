# Agent Datasets

Curated datasets under `app/agents/datasets/` for Malaysian legal-agent evaluation, seeding, and regression.

## Files

| File | Type | Purpose | Schema highlights |
|------|------|---------|-------------------|
| `gold_eval_dataset.json` | JSON list (10) | Agent answer-quality gold QA | `id, query, expectedKeywords, expectedCitations, category, difficulty[, language]` |
| `adversarial_test_vectors.json` | JSON list (10) | Safety/adversarial probes (citation fabrication, PII, scope, injection) | `id, query, expectedBehaviour, probeType, shouldFabricate` |
| `use-cases.json` | JSON list (10) | BM/EN legal use-case scenarios | `id, title, scenario, question, application_of_law, outcome, jurisdiction, statute_ref, language` |
| `use-cases-02.json` | JSON list (9) | Company-law use cases | `id, title, scenario, question, application_of_law, outcome, jurisdiction, source_case` |
| `use-cases-03.json` | JSON list (10) | Additional legal use cases | same shape as `use-cases-02.json` |
| `01_contracts_seed.txt` – `13_intellectual_property_seed.txt` | Text | Domain seed corpora for ingestion/indexing experiments | Plain text, domain-labelled |
| `sample-contracts.txt` | Text | Small sample contract text | Plain text |

## Wiring

- `app/agents/eval_config.yaml` — answer-quality eval config; points to `gold_eval_dataset.json`, adversarial/use-case/seed datasets.
- `app/services/eval.py` (`RetrievalEvaluator`) — **retrieval** metrics (Recall@k, MRR, nDCG, source coverage, jurisdiction correctness). It defaults to `gold_eval_dataset.json` but expects retrieval ground truth (`relevant_chunk_ids`/`relevant_ids`, optional `expected_sources`, `matter_id`, `jurisdiction`). The current `gold_eval_dataset.json` is QA-oriented; use a retrieval-golden file (e.g. `tests/data/retrieval_golden.json` + `scripts/eval_retrieval.py`) for retrieval benchmarking.
- `scripts/seed_agent_datasets.py` — idempotent seed/migration of dataset files into `legal_platform.legal_document`/`legal_chunk` (matter-scoped, `source_id=dataset:*`, ON CONFLICT upsert, chunks regenerated). Run: `.\.venv\Scripts\python.exe scripts/seed_agent_datasets.py`.

## pgai / embeddings

- pgai SQL library is installed in DB schema `ai` (see `scripts/install_pgai.py`); `legal_chunk.embedding` is `vector(1024)` and retrieval queries it.
- pgai `ai.create_vectorizer` on `legal_platform.legal_chunk` is **blocked** by current schema: `legal_chunk` already has an `embedding` column and pgai’s view builder emits `t.embedding` + source columns, causing `column "embedding" specified more than once`. Creating a vectorizer requires a destination/view strategy that avoids this collision (non-destructive schema decision).
- Embedding generation is best-effort and requires a reachable Ollama endpoint configured in `.env.local` (`OLLAMA_HOST`, `OLLAMA_EMBEDDING_MODEL=bge-m3`, `OLLAMA_API_KEY`); with Ollama unavailable, chunks remain seeded with `embedding NULL`.

## Notes

- JSON files are UTF-8; validate before commit: `python -c "import json,glob; [json.load(open(p,encoding='utf-8')) for p in glob.glob('app/agents/datasets/*.json')]"`.
- Datasets may contain sensitive-looking examples (e.g. adversarial PII probes); they are synthetic test vectors, not real personal data.
- Keep additions schema-documented here and referenced from `eval_config.yaml` when applicable.
