---
title: Environment Variables
id: environment-variables
order: 5
---

# Environment Variables

Copy `.env.example` to `.env` before running services.

```bash
cp .env.example .env
```

## Configuration Flow

```mermaid
flowchart LR
    Env[".env / runtime env vars"] --> Next["Next.js (server-side proxy/UI build)"]
    Env --> API["FastAPI plugin"]
    Env --> Workers["BullMQ workers"]
    Next -->|BACKEND_URL| API
    API -->|DATABASE_URL / REDIS_URL / secrets| Infra[(Postgres + Redis)]
    Workers -->|DATABASE_URL / REDIS_* / OLLAMA_*| Infra
    Workers -->|OLLAMA_URL / LLM_MODEL / EMBED_MODEL| Models["Ollama / model providers"]
```

## Core (Current Stack)

| Variable | Example / Default | Used by | Purpose |
|---|---|---|---|
| `APP_URL` | `https://lawmate.example.com` | Backend/app links | Public app URL / redirects |
| `BACKEND_URL` | `http://localhost:8000` | Next.js proxy | FastAPI origin for `app/api/v1/[...path]/route.ts` |
| `DATABASE_URL` | `postgresql://...` | Backend/Prisma/workers | PostgreSQL + pgVector connection |
| `REDIS_URL` | `redis://localhost:6379` | Backend/workers | Redis connection (preferred) |
| `REDIS_HOST` / `REDIS_PORT` | `localhost` / `6379` | Workers/compat | Redis fallback style config |
| `API_PORT` | `8000` | Backend | FastAPI listen port |
| `LOG_LEVEL` | `warn` | Backend/workers | Logging level |

## Security / Secrets

| Variable | Required | Purpose |
|---|---:|---|
| `SESSION_SECRET` | Yes (prod) | Session/auth signing (32+ random chars) |
| `HMAC_SECRET` | Yes (prod) | Audit/signing integrity secret (32+ random chars) |
| `ENCRYPTION_KEY` | Yes (prod) | Encrypts BYOK/provider credentials (separate 32+ random chars) |

> Do not reuse placeholder values in production. Rotate secrets carefully (password/session compatibility may be affected).

## LLM / Embeddings

| Variable | Default / Example | Purpose |
|---|---|---|
| `OLLAMA_URL` | `http://localhost:11434` | Local Ollama endpoint |
| `LLM_MODEL` | `llama3.1` | Default model |
| `LLM_MODEL_FALLBACK` | `llama3.2:1b` | Fallback model |
| `EMBED_MODEL` | `mxbai-embed-large` | Embedding model |
| `OPENAI_API_KEY` | empty | Optional OpenAI provider |
| `OPENROUTER_API_KEY` | empty | Optional OpenRouter provider |
| `DEEPINFRA_API_KEY` | empty | Optional DeepInfra provider |

## Frontend / Misc

| Variable | Purpose |
|---|---|
| `NEXTAUTH_SECRET` | Present in some docs/configs; verify actual usage before relying on it |
| `CONFIDENCE_THRESHOLD` | Retrieval/agent tuning |
| `ALERT_DELAY_HOURS` | Monitoring/alert tuning |

## `.env` Loading Notes

- Next.js and Node scripts commonly read `.env`/`.env.local` depending on command/runtime.
- Docker Compose files wire env vars explicitly for containers.
- The FastAPI plugin also reads environment variables from process/env-file configuration.

## Production Checklist

- [ ] Set strong random `SESSION_SECRET`, `HMAC_SECRET`, `ENCRYPTION_KEY` (32+ chars each)
- [ ] Set `DATABASE_URL` to managed PostgreSQL with pgVector enabled
- [ ] Set `REDIS_URL` (or host/port) to persistent Redis
- [ ] Set `BACKEND_URL` correctly for container networking (`http://backend:8000` in prod compose)
- [ ] Configure model provider credentials/endpoints intentionally
- [ ] Keep `LOG_LEVEL` at `warn`/`info` as appropriate
- [ ] Never commit `.env` or secrets
