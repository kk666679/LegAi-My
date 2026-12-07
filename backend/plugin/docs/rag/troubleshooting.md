# RAG Troubleshooting

| Symptom | Likely cause | Action |
|---|---|---|
| `RAG query returns fallback answer` | LLM not configured/reachable | Set `TGI_SMALL_URL`/`TGI_LARGE_URL` to reachable OpenAI-compatible endpoints; check `/health` capabilities |
| `retrieval_count=0` | No matter-scoped chunks or query mismatch | Confirm document ingested, `app.matter_id` matches, and chunks exist in `legal_platform.legal_chunk` |
| `Embeddings unavailable` | Ollama/pgai embedding runtime missing | Start Ollama, pull `bge-m3`, verify `OLLAMA_HOST`; run embedding backfill |
| `Cross-matter access denied` | RBAC/RLS working as designed | Ensure user is matter member; do not bypass with dev role in production |
| `Citation gate marks draft_only` | Missing/unverified citations or DB evidence gap | Ingest/verify source documents; inspect citation verification audit events |
| `Dockerfile build mismatch` | Dockerfiles updated to Python 3.14 | Dockerfiles now use `python:3.14-slim`; verify `pyproject.toml` target matches |
