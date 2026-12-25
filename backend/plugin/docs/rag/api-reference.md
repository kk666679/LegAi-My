# RAG API Reference (delta)

## Document ingestion

### `POST /v1/matters/{matter_id}/documents` (multipart)
- Auth: matter access required.
- Form: `file` (required), optional query/form fields `jurisdiction`, `language`, `doc_type`.
- Behavior: extract, classify, chunk, persist to `legal_platform.legal_document/legal_chunk`, best-effort embeddings.
- Response: `202` `DocumentOut`.

### `GET /v1/matters/{matter_id}/documents/{doc_id}/status`
- Auth: matter access required.
- Response: `{document_id, matter_id, filename, status, chunk_count, has_embeddings, legal_document_id, created_at}`.

### `DELETE /v1/matters/{matter_id}/documents/{doc_id}`
- Auth: matter access required.
- Deletes matter-scoped chunks, legal document, document record, and local storage file (best effort).

## Search

### `POST /v1/matters/{matter_id}/search`
Body: `{ "query": "...", "jurisdiction": "MY", "language": "en", "limit": 10 }`
Response: `{ "results": [...], "count": n }`

## RAG

### `POST /v1/matters/{matter_id}/rag/query`
Body:
```json
{
  "query": "What are PDPA obligations?",
  "top_k": 8,
  "jurisdiction": "MY",
  "language": "en",
  "verified_only": false,
  "include_context": false
}
```
Response: `RAGQueryResponse` with `answer`, `sources`, `citations`, `draft_only`, `verification_status`, `retrieval_count`, `grounded`, optional `context`.
