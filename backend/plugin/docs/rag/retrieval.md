# Retrieval

## Strategy

`RetrievalService.hybrid_search` uses PostgreSQL lexical search (`tsvector` + `websearch_to_tsquery`) as the baseline.

When `embedding` column has data and dense query path is available, it attempts hybrid RRF fusion (lexical + dense). On dense failure, it falls back to lexical-only.

## Matter isolation

- Sets `app.matter_id` via `set_config(..., true)` before matter-scoped reads.
- RLS policies on `legal_document` and `legal_chunk` require `current_setting('app.matter_id', true)` match.

## Query expansion

`LEGAL_SYNONYMS` expands common Malaysian legal abbreviations (PDPA, MLJ, CLJ, LHDN, etc.) before lexical query.

## Limitations

- Dense path depends on Ollama/pgai embedding runtime and populated `embedding` vectors.
- Live managed DB is reachable for read-only smoke/count checks; full retrieval behavior with populated embeddings remains infrastructure-dependent.
