# RAG Ingestion

## Pipeline

1. Upload file via `POST /v1/matters/{matter_id}/documents`.
2. Validate/read bytes; compute SHA256; idempotent by `(matter_id, sha256)`.
3. Extract text by type: PDF (`pdfplumber`, optional OCR), DOCX (`python-docx`), HTML (`beautifulsoup4`), text/markdown fallback.
4. Classify metadata (doc type, jurisdiction heuristic, language/system default).
5. Chunk text with overlap (`MAX_CHUNK_CHARS=2000`, `CHUNK_OVERLAP_CHARS=200`).
6. Persist `legal_document` + `legal_chunk` in `legal_platform` and `document_records` metadata.
7. Best-effort embeddings via `EmbeddingService.embed_document_chunks`; ingestion still succeeds if embedding provider unavailable.

## Status

`GET /v1/matters/{matter_id}/documents/{doc_id}/status` returns `stored|chunked|embedded|indexed` based on chunk/embedding presence.

## Deletion

`DELETE /v1/matters/{matter_id}/documents/{doc_id}` deletes chunks, legal document, document record, and local stored file (best effort).
