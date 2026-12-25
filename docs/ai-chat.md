---
title: AI Chat Integration
id: ai-chat
order: 1
---

# AI Chat Integration (Current State)

This document describes the current chat/assistant integration points in the repository and the gaps to be aware of.

## Current Reality

- The Next.js app exposes a legal workspace UI under `app/legai/`.
- The frontend API bridge is `app/api/v1/[...path]/route.ts` (proxy to FastAPI).
- There is **no** `app/api/chat/route.ts` streaming SSE route in the current codebase.
- The root `clients.ts` maps `agents.rag` to `POST /v1/matters/{matterId}/rag/query` and `agents.search/retrieve` to `POST /v1/matters/{matterId}/search`.

## Current Chat/RAG Path

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant UI as Next.js /legai UI
    participant C as clients.ts (fetch)
    participant P as /api/v1 proxy
    participant F as FastAPI /v1
    participant R as Retrieval/RAG services
    participant DB as PostgreSQL + pgVector
    participant L as LLM provider (optional)

    U->>UI: Ask legal question
    UI->>C: agents.rag / agents.search
    C->>P: POST /api/v1/matters/{id}/rag/query (or /search)
    P->>F: Forward to FastAPI
    F->>R: Build retrieval/RAG response
    R->>DB: Retrieve matter/document chunks
    DB-->>R: Evidence/results
    R->>L: Generate answer (if configured)
    L-->>R: Draft/answer text
    R-->>F: JSON response
    F-->>P: JSON
    P-->>C: JSON
    C-->>UI: Render answer/evidence
```

## Frontend Integration Pattern (Current)

Use the existing API client mapping (or equivalent fetch call) to query the matter-scoped RAG endpoint through the Next.js proxy:

```ts
// Example shape (conceptual)
await fetch("/api/v1/matters/<matterId>/rag/query", {
  method: "POST",
  headers: {
    "content-type": "application/json",
    authorization: `Bearer ${token}`,
  },
  body: JSON.stringify({
    query: "Summarise the applicable Malaysian law on this issue",
    top_k: 5,
  }),
});
```

`clients.ts` also normalizes backend response envelopes for React Query hooks.

## Backend Endpoint Used by the UI Client

- `POST /v1/matters/{matter_id}/search` — retrieval/search
- `POST /v1/matters/{matter_id}/rag/query` — matter-scoped RAG query

The FastAPI implementation lives in `backend/plugin/app/main.py` and delegates to retrieval/RAG services.

## Streaming (Not Currently Wired)

A TanStack AI streaming route (`app/api/chat/route.ts`) can be added in the future, but it is not present now. If you add it:

1. Create `app/api/chat/route.ts` in the Next.js app.
2. Decide provider routing (Ollama/OpenAI/DeepInfra) and auth model.
3. Ensure it uses server-side env vars only.
4. Update `clients.ts`/UI hooks to consume the stream.
5. Update this doc and [wiring.md](./wiring.md).

## Practical Notes

- Prefer the existing `/api/v1` proxy for authenticated matter-scoped operations.
- Do not expose backend secrets to the browser.
- Treat model output as draft/legal-assist output; preserve citation and human-review workflows.
