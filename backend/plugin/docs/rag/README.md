# RAG in Legai-My

This repository implements a PostgreSQL-first Retrieval-Augmented Generation (RAG) stack for the Legai-My Malaysian legal platform.

## Current status

- **Implemented and tested in this environment**: document ingestion pipeline, chunk persistence to `legal_platform`, lexical retrieval, RAG query endpoint, citation-gated draft responses, matter-scoped API access checks, mocked end-to-end RAG tests.
- **Implemented but infrastructure-dependent**: dense embedding generation (Ollama/bge-m3), pgai vectorizer/worker workflows, live LLM generation (TGI/vLLM/OpenAI-compatible endpoint), OCR/pdf2image/tesseract for scanned PDFs.
- **Partially verified against live managed PostgreSQL**: read-only DB smoke and counts are available; Ollama/TGI services and Docker runtime remain unavailable. Do not claim full live end-to-end RAG execution without those services.

## Key endpoints

- `POST /v1/matters/{matter_id}/documents` - upload + extract + chunk + persist (best-effort embedding)
- `GET /v1/matters/{matter_id}/documents/{doc_id}/status` - ingestion status
- `DELETE /v1/matters/{matter_id}/documents/{doc_id}` - delete record/chunks/document
- `POST /v1/matters/{matter_id}/search` - hybrid retrieval (lexical; dense when embeddings available)
- `POST /v1/matters/{matter_id}/rag/query` - grounded draft answer with citations

## Safety

- Matter-scoped access enforced via `require_matter_access` on matter endpoints.
- RLS is enabled/forced on `legal_platform.legal_document` and `legal_platform.legal_chunk` in live baseline; services set `app.matter_id`.
- Citation gate is fail-closed: unverified citations keep output draft-only.
- No fabricated legal authorities; evidence-insufficient responses are explicit.
