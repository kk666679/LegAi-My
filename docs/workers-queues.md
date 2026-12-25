---
title: BullMQ Workers & Queues
id: workers-queues
order: 9
---

# BullMQ Workers & Queues (Current)

LAW MATE uses standalone Node.js BullMQ workers under `workers/` with Redis-backed queues.

## Worker Inventory

| Queue name | Worker file | Concurrency (code) | Purpose |
|---|---|---:|---|
| `legal-retrieval` | `workers/legal-retrieval.js` | 3 | Hybrid retrieval / pgVector search |
| `legal-analysis` | `workers/legal-analysis.js` | 5 | Legal analysis / IRAC-style processing |
| `legal-drafting` | `workers/legal-drafting.js` | 2 | Draft generation |
| `legal-validation` | `workers/legal-validation.js` | 3 | Citation/validation checks |
| `legal-audit` | `workers/legal-audit.js` | 10 | Audit logging tasks |
| `legal-orchestrator` | `workers/legal-orchestrator.js` | 5 | Workflow orchestration / fan-out |
| `legal-privacy` | `workers/legal-privacy.js` | 5 | Privacy/PII processing |
| `legal-debate` | `workers/legal-debate.js` | 1 | Debate simulation |
| `legal-monitoring` | `workers/legal-monitoring.js` | 5 | Monitoring/alerts |
| `legal-indexing` | `workers/legal-indexing.js` | 2 | Ingestion/indexing/embeddings |
| `legal-testing` | `workers/legal-testing.js` | 1 | Test/evaluation jobs |
| `legal-sandbox` | `workers/legal-sandbox.js` | 2 | Sandbox execution |
| `ai-developer` | `workers/ai-developer.js` | (see file) | Dev utility worker |

> Concurrency values above reflect worker constructors in code where visible; confirm individual files when tuning.

## Runtime Flow

```mermaid
flowchart TD
    API["FastAPI / backend services"] --> Q[("Redis / BullMQ queues")]
    Q --> R["legal-retrieval"]
    Q --> A["legal-analysis"]
    Q --> D["legal-drafting"]
    Q --> V["legal-validation"]
    Q --> AU["legal-audit"]
    Q --> O["legal-orchestrator"]
    Q --> P["legal-privacy"]
    Q --> DB["legal-debate"]
    Q --> M["legal-monitoring"]
    Q --> I["legal-indexing"]
    Q --> T["legal-testing"]
    Q --> S["legal-sandbox"]
    Q --> DEV["ai-developer"]

    R --> DBX[("PostgreSQL / pgVector")]
    A --> DBX
    D --> DBX
    V --> DBX
    AU --> DBX
    O --> Q
    P --> DBX
    DB --> DBX
    M --> DBX
    I --> DBX
    T --> DBX
    S --> DBX
    DEV --> DBX
```

## Starting Workers

There is no root `workers:all` script in `package.json` at the moment. Run workers individually:

```bash
node workers/legal-orchestrator.js
node workers/legal-retrieval.js
node workers/legal-analysis.js
node workers/legal-drafting.js
node workers/legal-validation.js
node workers/legal-audit.js
```

Run others (`legal-privacy`, `legal-debate`, `legal-monitoring`, `legal-indexing`, `legal-testing`, `legal-sandbox`, `ai-developer`) as needed.

## Environment

Workers typically require:

- `REDIS_HOST` / `REDIS_PORT` (or Redis URL config used by your setup)
- `DATABASE_URL` (for Prisma/Postgres-backed workers)
- `OLLAMA_URL` / model env vars (for model/embedding workers)

## Operational Checks

- FastAPI health: `GET /health`
- Provider health: `GET /health/providers`
- Redis/Postgres availability via Docker Compose logs

```bash
docker compose ps
docker compose logs redis --tail=100
docker compose logs postgres --tail=100
```

## Notes

- Some docs in this repo still reference `npm run workers:all` or a `legal-contract-review` queue; those are not reflected in the current root scripts/worker filenames.
- Keep worker docs aligned with actual filenames under `workers/` and queue names in code.
