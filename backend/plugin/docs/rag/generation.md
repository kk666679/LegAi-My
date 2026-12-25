# RAG Generation & Citations

## Generation

`POST /v1/matters/{matter_id}/rag/query` calls `RAGService.query`:

1. Retrieve top-k matter-scoped evidence.
2. Build bounded context (character budget).
3. If LLM configured, generate grounded answer with strict system prompt.
4. If LLM unavailable/fails, return evidence-based fallback draft answer.
5. Run `CitationGate` (DB-first, fail-closed) and mark output `draft_only` when verification is incomplete.

## Citation behavior

- Sources include `source_id`, `citation`, `chunk_id`, `document_id`, paragraph/page refs when present.
- Answers must not fabricate authorities; insufficient evidence returns explicit insufficiency.
- Verification status is `draft_unverified` unless gate passes.

## Configuration

- `TGI_SMALL_URL` / `TGI_LARGE_URL` / model names in `app/core/config.py`.
- Default local endpoints are treated as unconfigured for fail-closed behavior unless explicitly usable.
