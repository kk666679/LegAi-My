---
title: Infrastructure & Deployment
id: infrastructure
order: 11
---

# Infrastructure Notes (Current)

This page summarizes infra/deployment assets that exist in the repo today.

## What Exists

- `docker-compose.yml` — local Postgres (pgVector) + Redis
- `docker-compose.prod.yml` — Postgres + Redis + backend + frontend + Caddy
- `Dockerfile` — Next.js frontend image
- `Dockerfile.backend` — FastAPI backend image
- `Caddyfile` — reverse proxy routing
- `.github/workflows/ci.yml` — CI workflow
- `.github/workflows/security.yml` — security scan workflow

## What Is Referenced Elsewhere but Not Present

The following are mentioned in older docs but were not found in the repository root:

- `fly.toml`
- `fly.backend.toml`
- `pnpm-lock.yaml`
- `pnpm-workspace.yaml`

Treat Fly.io/pnpm deployment instructions as **not currently repo-backed** unless those files are added.

## Production Topology (Compose)

```mermaid
flowchart TB
    Internet[Client traffic] --> Caddy[Caddy :80]
    Caddy -->|/health*, /metrics| Backend[FastAPI backend :8000]
    Caddy -->|all other routes| Frontend[Next.js frontend :3000]
    Frontend -->|server-side BACKEND_URL| Backend
    Backend --> PG[(PostgreSQL + pgVector)]
    Backend --> Redis[(Redis)]
```

## CI (Actual Workflow Summary)

`.github/workflows/ci.yml` currently:
- Runs frontend job on Node 24
- Installs deps with `npm install --legacy-peer-deps --no-audit --no-fund`
- Runs `npm run db:generate`, `npm run lint`, `npm run type-check`, `npm run test:autoclaw`, `npm run build`, `npm run i18n:eval`
- Runs backend job and builds `Dockerfile.backend`
- Runs backend test step in `backend` (conditional via `npm test --if-present`)

> Note: Some scripts referenced by CI (e.g. `test:autoclaw`, `i18n:eval`) may not be defined in the current root `package.json`. Verify CI scripts before relying on this workflow.

## Reverse Proxy (Caddy)

Current `Caddyfile` behavior:
- Proxies `/health*` to backend
- Proxies `/metrics` to backend
- Proxies all other paths to frontend

This keeps a single-origin deployment surface.

## Package Manager

Use **npm** for this repo (root `package-lock.json` is present).

```bash
npm install
```

## Recommended Hardening Before Production

- Add TLS/domain config in `Caddyfile`
- Set strong secrets (`SESSION_SECRET`, `HMAC_SECRET`, `ENCRYPTION_KEY`)
- Use managed Postgres/Redis with backups
- Run workers as supervised processes/containers
- Add monitoring/alerts for health endpoints and queue backlogs
