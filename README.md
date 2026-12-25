# LAWMATE ⚖️🤖

![Version](https://img.shields.io/badge/version-1.2.6-blue?style=flat)
![Next.js](https://img.shields.io/badge/Next.js-16.5.3-black?style=flat&logo=next.js)
![Node](https://img.shields.io/badge/Node-%3E%3D24-green?style=flat&logo=node.js)
![TypeScript](https://img.shields.io/badge/TypeScript-7.1.2-blue?style=flat&logo=typescript)
![Prisma](https://img.shields.io/badge/Prisma-7-2D3748?style=flat&logo=prisma)
![License](https://img.shields.io/badge/License-MIT-yellow?style=flat)

**The Legal AI Operating Platform for your legal team.**

LAW MATE is a Malaysian legal-tech platform that combines a Next.js workspace, a FastAPI backend plugin, PostgreSQL + pgVector, Redis/BullMQ workers, and OpenClaw agent skills. It is designed for evidence-grounded legal research, drafting, review, HITL-governed agent actions, and auditable operations.

> AI augments lawyers — it does not replace professional judgment.

## Current Implementation Snapshot

- **Frontend:** Next.js 16 App Router (`app/`) with landing page and LAW MATE workspace routes under `app/legai/`.
- **API bridge:** Next.js route `app/api/v1/[...path]/route.ts` proxies `/api/v1/*` requests to the FastAPI backend (`BACKEND_URL`, default `http://localhost:8000`).
- **Backend plugin:** FastAPI app in `backend/plugin/app/main.py` exposing `/health*`, `/metrics`, and `/v1/*` endpoints (auth, documents, matters, approvals, search, RAG, agent runs, drafting/debate/contracts/provider utilities) and mounting MCP at `/mcp`.
- **Data model:** Prisma schema (`prisma/schema.prisma`) defines 43 models and 5 enums for auth/multi-tenancy, legal operations, drafting workspace, HITL/approvals, governance, billing, and BYOK/provider config.
- **Workers:** 13 BullMQ worker processes in `workers/` for retrieval, analysis, drafting, validation, audit, orchestration, privacy, debate, monitoring, indexing, testing, sandbox, and AI developer tasks.
- **Agent config:** OpenClaw commands/skills/workflows/config live under `.openclaw/`.
- **Local infra:** `docker-compose.yml` provides PostgreSQL (pgVector) and Redis; `docker-compose.prod.yml` adds frontend, backend, and Caddy.

## Architecture

```mermaid
flowchart TB
    User[Legal User / Operator]

    subgraph FE["Frontend (Next.js 16, :3000)"]
        Landing["app/page.tsx<br/>Landing"]
        Legai["app/legai/*<br/>Workspace UI"]
        I18N["app/api/i18n/messages<br/>Locale messages"]
        Proxy["app/api/v1/[...path]<br/>Backend proxy"]
    end

    subgraph BE["Backend Plugin (FastAPI, :8000)"]
        Health["/health, /metrics"]
        V1["/v1/* REST endpoints"]
        MCP["/mcp FastMCP mount"]
        Services["Services: documents, RAG, retrieval,<br/>agents, approvals, audit, matters"]
    end

    subgraph Data["Data & Queue"]
        PG[("PostgreSQL + pgVector")]
        Redis[("Redis / BullMQ")]
    end

    subgraph Workers["Worker Processes (workers/*.js)"]
        W1["retrieval"]
        W2["analysis"]
        W3["drafting"]
        W4["validation"]
        W5["audit"]
        W6["orchestrator"]
        W7["privacy"]
        W8["debate"]
        W9["monitoring"]
        W10["indexing"]
        W11["testing"]
        W12["sandbox"]
        W13["ai-developer"]
    end

    subgraph LLM["Model / Tooling"]
        Ollama["Ollama (local models)"]
        OpenClaw[".openclaw skills/commands/workflows"]
    end

    User --> Landing
    User --> Legai
    Legai --> I18N
    Legai --> Proxy
    Proxy --> V1
    User -. direct API / ops .-> Health
    V1 --> Services
    Services --> PG
    Services --> Redis
    MCP --> Services
    Redis --> Workers
    Workers --> PG
    Workers --> Ollama
    W6 -. coordinates .-> Redis
    OpenClaw -. agent/tool definitions .-> Services
```

## Request & Data Flow

```mermaid
sequenceDiagram
    autonumber
    participant U as User Browser
    participant N as Next.js App
    participant P as /api/v1 proxy
    participant F as FastAPI /v1
    participant DB as PostgreSQL + pgVector
    participant Q as Redis/BullMQ
    participant W as Worker
    participant O as Ollama/LLM

    U->>N: Open /legai workspace
    N->>P: Fetch /api/v1/*
    P->>F: Forward request (relay auth/client IP)
    alt Synchronous API path
        F->>DB: Read/write matter/document/auth data
        DB-->>F: Result
        F-->>P: JSON response
        P-->>N: Response
        N-->>U: Render UI
    else Async agent path
        F->>Q: Enqueue job (trace/user/matter context)
        Q-->>F: Job accepted / run id
        F-->>P: Accepted response
        P-->>N: Status
        W->>Q: Consume job
        W->>DB: Load context / vectors / records
        W->>O: Embed or generate (when configured)
        O-->>W: Model output
        W->>DB: Persist output + audit/provenance
        N->>P: Poll status/result
        P->>F: Fetch run/document/approval status
        F->>DB: Read latest state
        F-->>N: Updated state
    end
```

## Agent Workflow (Orchestration + HITL)

```mermaid
flowchart TD
    A[User request / workflow trigger] --> B[Orchestrator queue]
    B --> C[Retrieval fan-out]
    C --> C1[Federal / court-filtered retrieval]
    C --> C2[Appeal / court-filtered retrieval]
    C --> C3[High court / court-filtered retrieval]
    C --> C4[Malay/broad retrieval]
    C1 --> D[Analysis / IRAC reasoning]
    C2 --> D
    C3 --> D
    C4 --> D
    D --> E{Draft needed?}
    E -->|Yes| F[Drafting worker]
    E -->|No| G[Validation worker]
    F --> G[Validation / citation checks]
    G --> H{HITL level requires approval?}
    H -->|L0-L1 auto| I[Return result + audit trail]
    H -->|L2-L5 gated| J[Approval queue / human review]
    J -->|Approved| K[Execute or release output]
    J -->|Rejected| L[Record rejection + audit]
    K --> I
    L --> I
```

## Repository Structure

```mermaid
flowchart LR
    Root["LegAi-My-main/"]

    Root --> App["app/<br/>Next.js routes, layouts, API proxy, i18n"]
    Root --> Components["components/<br/>UI and feature components"]
    Root --> Lib["lib/<br/>navigation, permissions, backend proxy, utils"]
    Root --> Workers["workers/<br/>BullMQ worker processes"]
    Root --> Prisma["prisma/<br/>schema.prisma"]
    Root --> Backend["backend/plugin/<br/>FastAPI app, services, schemas, tests"]
    Root --> OpenClaw[".openclaw/<br/>agent config, commands, skills, workflows"]
    Root --> Docs["docs/<br/>deployment, wiring, infra, AI, workers"]
    Root --> Tests["tests/<br/>AutoClaw/unit-style test scripts"]
    Root --> Scripts["scripts/<br/>LOM sync/health utilities"]
    Root --> Infra["docker-compose*.yml, Dockerfiles, Caddyfile"]

    App --> Legai["app/legai/(public|auth|dashboard)"]
    App --> Api["app/api/v1/[...path]/route.ts"]
    Backend --> Main["app/main.py / v1 endpoints / MCP mount"]
```

## Frontend Routes (Current)

| Route | Purpose |
|---|---|
| `/` | Public landing page |
| `/legai` | Dashboard/workspace entry |
| `/legai/assistant` | AI command center / assistant workspace |
| `/legai/matters` | Matters and case views |
| `/legai/contracts` | Contract review workspace |
| `/legai/documents` | Document management views |
| `/legai/research` | Research workspace routes |
| `/legai/agents` | Agent registry/history/live views (routed) |
| `/legai/debate` | Debate simulation |
| `/legai/hitl` | HITL/approvals workspace |
| `/legai/automations` | Automation views |
| `/legai/settings` | Settings and administration views |

The dashboard navigation is defined in `lib/navigation.ts` and includes additional nested routes (some are served by existing pages and/or catch-all routing under the dashboard segment).

## Backend API Surface (Current)

The FastAPI plugin (`backend/plugin/app/main.py`) currently includes endpoints for:

- Health/ops: `/health`, `/health/providers`, `/health/tokenizers`, `/metrics`
- Auth: `/v1/auth/signup`, `/v1/auth/register`, `/v1/auth/login`, `/v1/auth/me`, user role endpoints
- Documents: matter document upload/list/get/delete/status, global document list/stats
- Search/RAG: `/v1/matters/{matter_id}/search`, `/v1/matters/{matter_id}/rag/query`
- Agent runs: `/v1/matters/{matter_id}/agents/{agent_type}/run`, `/v1/agent-runs/{run_id}`
- HITL/approvals: approval list/stats/get/approve/reject
- Audit: `/v1/matters/{matter_id}/audit`
- Drafting/debate/contracts/provider helper endpoints used by workspace modules
- MCP mount: `/mcp`

## Workers (Current)

| Worker file | Queue / purpose |
|---|---|
| `workers/legal-retrieval.js` | `legal-retrieval` — pgVector/Ollama hybrid retrieval |
| `workers/legal-analysis.js` | `legal-analysis` — analysis/IRAC-style processing |
| `workers/legal-drafting.js` | `legal-drafting` — draft generation |
| `workers/legal-validation.js` | `legal-validation` — citation/validation checks |
| `workers/legal-audit.js` | `legal-audit` — audit logging tasks |
| `workers/legal-orchestrator.js` | `legal-orchestrator` — workflow fan-out/coordination |
| `workers/legal-privacy.js` | `legal-privacy` — privacy/PII handling tasks |
| `workers/legal-debate.js` | `legal-debate` — debate simulation jobs |
| `workers/legal-monitoring.js` | `legal-monitoring` — monitoring/alerts tasks |
| `workers/legal-indexing.js` | `legal-indexing` — ingestion/chunking/embedding/indexing |
| `workers/legal-testing.js` | `legal-testing` — evaluation/testing jobs |
| `workers/legal-sandbox.js` | `legal-sandbox` — isolated sandbox execution |
| `workers/ai-developer.js` | `ai-developer` — development utility worker |

## Quick Start (Local)

### Prerequisites

- Node.js `>=24`
- npm
- Docker (PostgreSQL + Redis)
- Ollama (for local model features)
- Python 3.14+ (for `backend/plugin` local development, optional if using Docker only)

### Setup

```bash
# 1. Install dependencies
npm install

# 2. Configure environment
cp .env.example .env
# Set at minimum: DATABASE_URL, REDIS_URL/REDIS_HOST+REDIS_PORT,
# SESSION_SECRET, HMAC_SECRET, ENCRYPTION_KEY

# 3. Start local infrastructure
docker compose up -d

# 4. Generate Prisma client and sync schema
npm run db:generate
npm run db:push

# 5. (Optional) Pull local models
ollama pull llama3.1
ollama pull mxbai-embed-large

# 6. Start Next.js app
npm run dev
```

### Run the FastAPI plugin locally (separate terminal)

```bash
cd backend/plugin
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Run workers (separate terminal(s))

Workers are Node.js processes and expect Redis/Postgres/Ollama env vars as applicable.

```bash
node workers/legal-orchestrator.js
node workers/legal-retrieval.js
node workers/legal-analysis.js
# ...run other workers as needed
```

## Docker / Production Compose

- `docker-compose.yml`: local PostgreSQL (`pgvector/pgvector:pg16`) + Redis.
- `docker-compose.prod.yml`: production-style stack with `postgres`, `redis`, `backend`, `frontend`, and `caddy`.
- `Caddyfile`: routes `/health*` and `/metrics` to backend and all other traffic to frontend.

```bash
docker compose -f docker-compose.prod.yml --env-file .env up -d --build
```

## Environment Variables

See [.env.example](./.env.example) for the full list. Key values:

```bash
# Core
DATABASE_URL=postgresql://...
REDIS_URL=redis://...
BACKEND_URL=http://localhost:8000

# Security (32+ random chars; production should fail closed on weak/missing values)
SESSION_SECRET=...
HMAC_SECRET=...
ENCRYPTION_KEY=...

# Models
OLLAMA_URL=http://localhost:11434
LLM_MODEL=llama3.1
EMBED_MODEL=mxbai-embed-large
```

## Scripts (Root `package.json`)

```bash
npm run dev            # Start Next.js dev server
npm run build          # Build Next.js
npm run start          # Start Next.js production server
npm run preview        # Build + start
npm run lint           # TypeScript no-emit check
npm run type-check     # TypeScript no-emit check
npm run test           # AutoClaw/worker logic tests (node --test ...)

npm run db:generate    # Prisma generate
npm run db:migrate     # Prisma migrate dev
npm run db:push        # Prisma db push
npm run db:studio      # Prisma Studio

npm run lom:sync       # Sync LOM dataset
npm run lom:health     # LOM health check
```

## Documentation

- [AGENTS.md](./AGENTS.md) — agent swarm, safety rules, HITL model
- [CONTRIBUTING.md](./CONTRIBUTING.md) — local setup and contribution workflow
- [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md) — community expectations
- [SECURITY.md](./SECURITY.md) — vulnerability reporting policy
- [SUPPORT.md](./SUPPORT.md) — support channels
- [GOVERNANCE.md](./GOVERNANCE.md) — decision-making model
- [MAINTAINERS.md](./MAINTAINERS.md) — maintainers and responsibilities
- [AUTHORS.md](./AUTHORS.md) — authors and contributors
- [CHANGE_LOG.md](./CHANGE_LOG.md) — changelog
- [docs/](./docs/) — architecture, deployment, wiring, workers/queues, and integration docs

## Safety & Compliance Notes

LAW MATE is designed with legal safety constraints:

- No fabricated authorities/citations.
- No silent high-impact autonomous actions.
- HITL levels gate sensitive actions.
- Audit/provenance-oriented operation model.
- PDPA-aware privacy/redaction intent in worker and governance design.
- Confidential/privileged data handling must follow configured model/data-class restrictions.

## License

MIT — see [LICENSE](./LICENSE).
