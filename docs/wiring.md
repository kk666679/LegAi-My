---
title: Frontend ↔ Backend Wiring
id: wiring
order: 2
---

# LAW MATE — Frontend ↔ Backend Wiring

Single-source-of-truth document for how the Next.js frontend, FastAPI backend, BullMQ workers, OpenClaw gateway, and external services connect.

For procedure-level APIs see [agent-api.md](agent-api.md). For tool catalogue see [tools.md](tools.md). For queue internals see [workers-queues.md](workers-queues.md).

---

## Process map

| Process | Entry | Port | Started by |
|---------|-------|------|------------|
| Frontend (Next.js) | `next dev` / `next start` | `3000` | `npm run dev:next` |
| Backend (FastAPI) | `backend/src/server.ts` | `8000` | `npm run api:dev` |
| Workers (12× BullMQ) | `workers/*.js` | n/a (Redis) | `npm run workers:all` |
| OpenClaw gateway | `openclaw agent` / `openclaw gateway` | `3002` | `npm run openclaw` |
| Streaming chat route | `app/api/chat/route.ts` | `3000` | (served by Frontend) |
| Backend v1 bridge | `app/api/v1/[...path]/route.ts` | `3000` | (served by Frontend) |

`npm run dev` runs Redis, all workers, the backend, and the frontend under `concurrently`.

---

## Request flow

### 1. Browser → Next.js route → FastAPI

```
Browser
  │  (HTTPS)
  ▼
Next.js :3000
  ├── app/api/v1/[...path]/route.ts   ← HTTP bridge
  │     uses BACKEND_URL ?? http://localhost:8000
  ▼
FastAPI :8000
  ▼
backend/plugin/app/main.py
  ▼
backend/plugin/app/services/* (matter, document, RAG, agent services)
  ▼
Either:
   a) synchronous logic (e.g. embeddings), or
   b) backend/src/queues/index.ts → BullMQ → workers/*.js
```

The browser talks to `/api/v1/...` (same origin). The catch-all route forwards the remaining path to FastAPI `/v1/...` on port `8000`.

### 2. Streaming chat (SSE)

```
Browser
  │
  ▼
POST /api/chat  →  app/api/chat/route.ts
                     validates the request and relays the stream
  ▼
FastAPI :8000 /v1/matters/{matterId}/rag/query
                     uses the configured retrieval and model providers
  ▼
JSON RAG response back to browser
```

No REST or queue involvement — the Next.js route relays the backend SSE stream. See [ai-chat.md](ai-chat.md).

### 3. OpenClaw gateway (Telegram / WhatsApp / HTTP)

```
Channel (Telegram / WhatsApp / HTTP :3002)
  │
  ▼
OpenClaw (.openclaw/index.js)
  ├── reads .openclaw/config.yml
  ├── resolves slash command via .openclaw/commands.yml
  ├── dispatches to tool via .openclaw/tools/ + .openclaw/skills/
  ▼
Either:
   a) direct Ollama call (read-only tools), or
   b) HTTP call to backend :8000/REST → queue → worker
```

OpenClaw does **not** start workers itself. Workers must be running (`npm run workers:all`) for queue-backed tools to succeed.

---

## Shared types

The frontend imports backend types directly to keep inputs/outputs in sync:

- `clients.ts` (repo root) — maps supported frontend operations to FastAPI `/v1` routes.
- Route source: `backend/plugin/app/main.py`.

> **Do not** create a parallel router in `app/` or `server/`. A previous shadow scaffold was removed.

---

## Environment wiring

| Var | Frontend read? | Backend read? | Notes |
|-----|----------------|----------------|-------|
| `BACKEND_URL` | server-side only | no | Preferred FastAPI origin for Next.js API relays; defaults to `http://localhost:8000` |
| `OLLAMA_URL` | no | yes | Read by backend services that connect to Ollama |
| `LLM_MODEL` / `LLM_MODEL_FALLBACK` | no | yes | Backend model configuration |
| `DATABASE_URL` | no | yes | Postgres + pgVector |
| `REDIS_URL` (or `REDIS_HOST`+`REDIS_PORT`) | no | yes | BullMQ + cache + event bus |
| `SESSION_SECRET` | no | yes | Backend session signing/validation secret |

Full list and defaults: [environment-variables.md](environment-variables.md).

---

## Auth + session

- The frontend `AuthProvider` calls the REST `auth.login`, `auth.signup`, `auth.register`, `auth.me`, and `auth.logout` procedures.
- The frontend stores the returned session token and includes it on subsequent REST requests.
- The Next.js REST relay forwards the token to FastAPI, whose `current_user` dependency validates it.
- Protected procedures use `protectedProcedure`; role- and permission-scoped operations use the corresponding backend guards.

---

## Frontend feature wiring

- Document creation uses `documents.create`; file uploads use `POST /api/blob/upload` before creating a document record.
- Matter deadline entry creates a `DEADLINE` matter event and updates the matter's current `deadlineAt`. The cross-matter view lists current matter deadline dates; it does not represent completion history.
- HITL queue views query supported action statuses and agent filters. Assignment, team, escalation-level, and authorization-level filters are marked unavailable where the backend has no matching filter.

## Event bus

The FastAPI plugin exposes health and agent-run status endpoints. Event streaming is not implemented in `backend/plugin/app/main.py`.

---

## Sandbox

`workers/legal-sandbox.js` runs untrusted tool code in an isolated container/pod, started by ` backend/plugin/app/sandbox.ts`. The `legal-sandbox` queue has its own concurrency (2) — see [workers-queues.md](workers-queues.md).

---

## Common wiring bugs (and fixes)

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Backend REST works, browser doesn't | Route handler missing | Verify `app/api/api/[REST]/route.ts` exists |
| `app/api/chat` returns 500 | `OLLAMA_URL` unreachable from frontend container | Set `OLLAMA_URL=http://ollama:11434` in `docker-compose.prod.yml` |
| OpenClaw tool call hangs | Workers not running | `npm run workers:all` |
| `Type 'IntersectionError'` in IDE | A backend router has a `never` type | Inspect the offending procedure's input/output Zod schema |
| Queue jobs stuck in `waiting` | Redis down or workers not started | `docker compose up -d redis && npm run workers:all` |
