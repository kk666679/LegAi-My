---
title: Agent API
id: agent-api
order: 3
---

# Agent & Backend API (Current)

This document describes the **current** FastAPI plugin API surface used by the LAW MATE frontend.

- Backend implementation: `backend/plugin/app/main.py`
- Frontend proxy: `app/api/v1/[...path]/route.ts` (forwards `/api/v1/*` -> `${BACKEND_URL}/v1/*`)
- Frontend client mapping: `clients.ts`

## Architecture

```mermaid
flowchart LR
    UI["Next.js UI / clients.ts"] --> Proxy["/api/v1/[...path] proxy"]
    Proxy --> API["FastAPI plugin /v1/*"]
    API --> DB[("PostgreSQL / pgVector")]
    API --> Q[("Redis / queues (where used)")]
    API --> S["Services (auth, matters, documents, RAG, approvals, agents)"]
```

## Auth

The frontend stores a token in `localStorage` (`lawmate_token`) and sends `Authorization: Bearer <token>`.

Common auth endpoints:

| Method | Path | Purpose |
|---|---|---|
| POST | `/v1/auth/signup` | Create org + admin user |
| POST | `/v1/auth/register` | Register/join org by slug |
| POST | `/v1/auth/login` | Login and return bearer token |
| GET | `/v1/auth/me` | Current user profile |
| GET | `/v1/auth/users` | List org users |
| PATCH | `/v1/auth/users/{user_id}/role` | Update user role |

## Core Resource Endpoints (Used by Frontend)

### Matters

| Method | Path | Notes |
|---|---|---|
| GET | `/v1/matters` | List matters (supports filters/pagination via router implementation) |
| POST | `/v1/matters` | Create matter |
| GET | `/v1/matters/stats` | Aggregate stats |
| GET | `/v1/matters/attention` | Attention-required view |
| GET | `/v1/matters/{matter_id}` | Matter detail |
| PATCH | `/v1/matters/{matter_id}` | Update matter |
| GET | `/v1/matters/{matter_id}/stats` | Matter stats |
| GET | `/v1/matters/{matter_id}/timeline` | Timeline events |
| POST | `/v1/matters/{matter_id}/events` | Add timeline event |
| GET | `/v1/matters/{matter_id}/risk-scores` | Risk scores |
| GET | `/v1/matters/{matter_id}/alerts` | Alerts |

### Documents

| Method | Path | Notes |
|---|---|---|
| GET | `/v1/matters/{matter_id}/documents` | List matter documents |
| POST | `/v1/matters/{matter_id}/documents` | Upload/ingest document (multipart) |
| GET | `/v1/matters/{matter_id}/documents/{doc_id}` | Get document |
| DELETE | `/v1/matters/{matter_id}/documents/{doc_id}` | Delete document |
| GET | `/v1/matters/{matter_id}/documents/{doc_id}/status` | Ingestion/status info |
| GET | `/v1/documents` | Global list (access-scoped) |
| GET | `/v1/documents/stats` | Global stats |
| GET | `/v1/documents/{doc_id}` | Global get by id (access-scoped) |

### Search / RAG / Agent Runs

| Method | Path | Notes |
|---|---|---|
| POST | `/v1/matters/{matter_id}/search` | Retrieval/search |
| POST | `/v1/matters/{matter_id}/rag/query` | Matter-scoped RAG query |
| POST | `/v1/matters/{matter_id}/agents/{agent_type}/run` | Start agent run |
| GET | `/v1/agent-runs/{run_id}` | Get agent run status/result |

Example (RAG query):

```json
POST /api/v1/matters/<matterId>/rag/query
{
  "query": "What are the PDPA obligations for data breach response?",
  "top_k": 5
}
```

## Approvals / HITL

| Method | Path | Notes |
|---|---|---|
| GET | `/v1/approvals` | List approvals (filters supported by backend) |
| GET | `/v1/approvals/stats` | Approval stats |
| GET | `/v1/approvals/{approval_id}` | Approval detail |
| POST | `/v1/approvals/{approval_id}/approve` | Approve action |
| POST | `/v1/approvals/{approval_id}/reject` | Reject action |
| GET | `/v1/matters/{matter_id}/approvals` | Pending matter approvals |

## Audit

| Method | Path | Notes |
|---|---|---|
| GET | `/v1/matters/{matter_id}/audit` | Matter audit events |

## Contracts / Debate / Drafting / Providers (Plugin Endpoints)

These endpoints exist in the FastAPI plugin and are mapped by `clients.ts` for selected UI modules:

- Contracts: `/v1/contracts`, `/v1/contracts/stats`, `/v1/contracts/expiring`, `/v1/contracts/{id}`, `/v1/contracts/{id}/analyze`
- Debate: `/v1/debate`, `/v1/debate/{job_id}`
- Drafting helpers: `/v1/drafting/quality`, `/v1/drafting/evidence`, `/v1/drafting/citations`
- Provider keys: `/v1/providers`, `/v1/providers/{key_id}`, `/v1/providers/{key_id}/active`

## Response Shapes / Normalization

The backend returns JSON objects (and some endpoints return arrays/lists depending on route). The frontend `clients.ts` normalizes common shapes for UI consumption (for example wrapping lists into `{ matters, total }`, `{ documents, total }`, `{ actions, items }`).

## Current Gaps / Notes

- The repo also contains older docs/examples using `/api/agents.*` or REST-style naming; the active frontend integration is the `/api/v1/*` proxy -> FastAPI `/v1/*` routes.
- Some modules in `clients.ts` are intentionally marked unsupported (`clients`, `billing`, `analytics`, `automations`, `workflows`).
- There is no SSE event stream endpoint documented/implemented in the FastAPI plugin (`/api/events/stream` is not present).
