---
title: Frontend ↔ Backend Wiring
id: wiring
order: 2
---

# Frontend ↔ Backend Wiring

This document describes how the current codebase connects the Next.js frontend, FastAPI plugin, Redis/BullMQ workers, and local model services.

## Process Map (Current)

| Process | Entry / Source | Default port | How started |
|---|---|---:|---|
| Next.js frontend | `app/` (`npm run dev`) | 3000 | `npm run dev` |
| Next.js API bridge | `app/api/v1/[...path]/route.ts` | 3000 | Served by Next.js |
| i18n messages route | `app/api/i18n/messages/route.ts` | 3000 | Served by Next.js |
| FastAPI backend plugin | `backend/plugin/app/main.py` | 8000 | `uvicorn app.main:app --reload --port 8000` (or Docker) |
| BullMQ workers | `workers/*.js` | n/a (Redis) | `node workers/<name>.js` (run as needed) |
| PostgreSQL + pgVector | `docker-compose.yml` / prod compose | 5432 | Docker Compose |
| Redis | `docker-compose.yml` / prod compose | 6379 | Docker Compose |
| Ollama (optional/local) | local install or container | 11434 | External/local service |
| OpenClaw gateway (optional) | `.openclaw/config.yml` | 3002 (config) | OpenClaw runtime (separate) |

> Root `package.json` currently exposes `dev/build/start/lint/test/db:* /lom:*` scripts only. It does **not** define `dev:next`, `api:dev`, or `workers:all`.

## Wiring Diagram

```mermaid
flowchart LR
    Browser[Browser]

    subgraph Next["Next.js (port 3000)"]
        UI["App Router pages<br/>app/*, app/legai/*"]
        I18N["GET /api/i18n/messages"]
        Proxy["/api/v1/[...path] proxy"]
    end

    subgraph API["FastAPI plugin (port 8000)"]
        V1["/v1/* REST endpoints"]
        Health["/health* /metrics"]
        MCP["/mcp (FastMCP mount)"]
    end

    subgraph Data["State"]
        PG[("PostgreSQL + pgVector")]
        Redis[("Redis")]
    end

    subgraph Workers["BullMQ workers (Node.js)"]
        W["workers/legal-*.js<br/>workers/ai-developer.js"]
    end

    Ollama["Ollama / model providers"]

    Browser --> UI
    UI --> I18N
    UI --> Proxy
    Proxy --> V1
    Browser -. ops/direct .-> Health
    V1 --> PG
    V1 --> Redis
    V1 --> MCP
    Redis --> W
    W --> PG
    W --> Ollama
```

## Request Flows

### 1. Browser -> Next.js Proxy -> FastAPI

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser
    participant N as Next.js /api/v1 proxy
    participant F as FastAPI /v1
    participant D as PostgreSQL
    participant R as Redis

    B->>N: /api/v1/matters (or other /api/v1/*)
    N->>N: relay client IP + Authorization
    N->>F: forward to BACKEND_URL/v1/*
    alt Sync path
        F->>D: query/update
        D-->>F: data
        F-->>N: JSON
        N-->>B: JSON
    else Async/queued path
        F->>R: enqueue/check async work
        F-->>N: accepted/result
        N-->>B: response
    end
```

- The browser calls same-origin `/api/v1/*`.
- `app/api/v1/[...path]/route.ts` forwards to `${BACKEND_URL}/v1/*` (default `http://localhost:8000`).
- The proxy relays client IP headers and `Authorization` when present.
- Hop-by-hop headers are stripped.

### 2. Frontend API Client (`clients.ts`)

The frontend uses `clients.ts` (React Query + `fetch`) to call FastAPI endpoints through `/api/v1`.

- Stores auth token in `localStorage` key `lawmate_token`.
- Sends `Authorization: Bearer <token>` when available.
- Maps frontend namespaces/procedures to concrete FastAPI routes (e.g. `matters.list`, `documents.create`, `hitl.listAll`, `agents.rag`).
- Uploads use `FormData` to `POST /api/v1/matters/{matterId}/documents`.

### 3. Workers (Async)

- Workers are standalone Node.js BullMQ consumers in `workers/`.
- They connect to Redis (`REDIS_HOST`/`REDIS_PORT`) and use project services/models (Prisma/DB/Ollama depending on worker).
- Start only the workers needed for the workflow you are testing.

## Environment Wiring

| Variable | Used by frontend | Used by backend/workers | Notes |
|---|---:|---:|---|
| `BACKEND_URL` | Yes (server-side proxy) | No | Origin for Next.js -> FastAPI relay |
| `DATABASE_URL` | No | Yes | PostgreSQL/pgVector connection |
| `REDIS_URL` / `REDIS_HOST` / `REDIS_PORT` | No | Yes | Redis connection for queues/cache |
| `SESSION_SECRET` | No | Yes | Session/auth signing (backend) |
| `HMAC_SECRET` | No | Yes | Signing/audit integrity (backend/workers) |
| `ENCRYPTION_KEY` | No | Yes | BYOK/provider secret encryption |
| `OLLAMA_URL` / `LLM_MODEL` / `EMBED_MODEL` | No | Yes | Local model config |

See [environment-variables.md](./environment-variables.md) for the full list.

## Current Caveats

- There is no `app/api/chat/route.ts` streaming chat route in the current `app/` tree; docs that reference it are legacy/aspirational unless reintroduced.
- The FastAPI plugin is the active backend surface. Some UI modules may still be partially wired; `clients.ts` throws explicit "Not connected" errors for unsupported namespaces.
- OpenClaw config files exist under `.openclaw/`, but OpenClaw runtime startup is separate from the Next.js/FastAPI processes.
