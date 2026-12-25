---
title: Deployment Guide
id: deployment
order: 8
---

# Deployment Guide (Current)

This guide reflects the files currently present in the repository (`docker-compose.yml`, `docker-compose.prod.yml`, `Dockerfile`, `Dockerfile.backend`, `Caddyfile`).

## Deployment Topology

```mermaid
flowchart TB
    Dev[Developer machine] -->|npm run dev| Next[Next.js :3000]
    Dev -->|uvicorn| API[FastAPI plugin :8000]
    Dev -->|node workers/*.js| Workers[BullMQ workers]
    Dev -->|docker compose up -d| Infra[Postgres + Redis]

    subgraph Prod["docker-compose.prod.yml"]
        Caddy[Caddy :80] --> FE[frontend :3000]
        Caddy --> BE[backend :8000]
        FE --> BE
        BE --> PG[(Postgres + pgVector)]
        BE --> R[(Redis)]
        Workers2[Workers - run separately] --> R
        Workers2 --> PG
    end
```

## Local Development (Recommended)

### 1. Prerequisites

- Node.js `>=24`
- npm
- Docker (for Postgres + Redis)
- Python 3.14+ (if running FastAPI locally outside Docker)
- Ollama (optional, for local model workflows)

### 2. Install and configure

```bash
npm install
cp .env.example .env
```

Set at minimum: `DATABASE_URL`, `REDIS_URL` (or `REDIS_HOST`/`REDIS_PORT`), `SESSION_SECRET`, `HMAC_SECRET`, `ENCRYPTION_KEY`.

### 3. Start infrastructure

```bash
docker compose up -d
```

This starts:
- PostgreSQL + pgVector (`pgvector/pgvector:pg16`)
- Redis (`redis:7-alpine`)

### 4. Prepare database

```bash
npm run db:generate
npm run db:push
```

### 5. Start app services

Frontend (Next.js):

```bash
npm run dev
```

Backend plugin (separate terminal):

```bash
cd backend/plugin
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Workers (separate terminals, as needed):

```bash
node workers/legal-orchestrator.js
node workers/legal-retrieval.js
```

## Production-Style Docker Compose

`docker-compose.prod.yml` defines:

- `postgres` (pgVector)
- `redis`
- `backend` (FastAPI plugin image)
- `frontend` (Next.js image)
- `caddy` (reverse proxy)

```bash
docker compose -f docker-compose.prod.yml --env-file .env up -d --build
```

### Routing (Caddy)

`Caddyfile` routes:
- `/health*` -> `backend:8000`
- `/metrics` -> `backend:8000`
- everything else -> `frontend:3000`

## Service URLs (Typical Local)

| Service | URL |
|---|---|
| Frontend | http://localhost:3000 |
| FastAPI health | http://localhost:8000/health |
| FastAPI providers health | http://localhost:8000/health/providers |
| FastAPI metrics | http://localhost:8000/metrics |
| Next.js proxy to backend | http://localhost:3000/api/v1/* |

## Operational Checks

```bash
# Containers
docker compose -f docker-compose.prod.yml ps

# Backend health
curl http://localhost:8000/health

# Frontend via Caddy (prod compose)
curl http://localhost/
```

## Notes / Caveats

- The root `package.json` does **not** define `dev:all`, `workers:all`, or backend start scripts. Use the commands above.
- `npm run dev` starts the Next.js app only.
- Some older docs mention `npm run dev` starting Redis/workers/backend together; that is not accurate for the current root scripts.
- OpenClaw is configured in `.openclaw/` but is not started by the provided npm scripts.
