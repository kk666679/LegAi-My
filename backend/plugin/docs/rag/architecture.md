# RAG Architecture

```mermaid
flowchart TD
  U[User / API Client] -->|Upload| ING[DocumentService.ingest]
  ING --> EX[Extract: PDF/DOCX/TXT/HTML]
  EX --> CH[Chunk + metadata]
  CH --> LD[(legal_platform.legal_document)]
  CH --> LC[(legal_platform.legal_chunk)]
  CH --> EMB[EmbeddingService - best effort]
  EMB --> LC

  U -->|Search/RAG Query| RET[RetrievalService.hybrid_search]
  RET -->|set_config app.matter_id| DB[(PostgreSQL + pgvector/pgai)]
  DB --> RET
  RET --> CTX[Context assembly]
  CTX --> LLM[TGI/OpenAI-compatible LLM]
  LLM --> GATE[CitationGate fail-closed]
  RET --> GATE
  GATE --> ANS[Draft grounded answer + citations]
```

## Components

| Component | Implementation | Status |
|---|---|---|
| Ingestion | `app/services/documents.py` | Implemented; OCR optional deps |
| Chunking | `DocumentService._chunk_text` | Implemented (char overlap) |
| Embeddings | `app/services/embeddings.py` | Implemented; requires Ollama/pgai runtime |
| Vector store | `legal_platform.legal_chunk.embedding vector(1024)` | Schema present; live embeddings blocked without Ollama |
| Retrieval | `app/services/retrieval.py` | Lexical + dense RRF fallback |
| Generation | `app/services/rag.py` | Grounded draft; LLM fallback when unconfigured |
| Citations | `app/services/citations.py` | DB-first, fail-closed gate |
| API | `app/main.py` | Matter-scoped endpoints |
| Security | `app/core/rbac.py`, RLS SQL policies | Implemented; live RLS verification env-dependent |
