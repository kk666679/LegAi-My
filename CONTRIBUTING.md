# Contributing to LAW MATE

Thank you for contributing to LAW MATE. This project handles legal-workflow software, so changes should be correct, auditable, and safe by default.

## Before You Start

- Read [README.md](./README.md) for setup and architecture.
- Read [AGENTS.md](./AGENTS.md) for the agent/HITL safety model.
- Read [SECURITY.md](./SECURITY.md) before reporting vulnerabilities.
- Read [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md) for community expectations.

## Development Setup

### Prerequisites

- Node.js `>=24` (see `package.json` engines)
- npm (repository includes `package-lock.json`)
- Docker (for PostgreSQL + pgVector and Redis)
- Ollama (for local model workflows)

### Local Setup

```bash
# 1. Install dependencies
npm install

# 2. Configure environment
cp .env.example .env
# Set DATABASE_URL, REDIS_URL/REDIS_HOST, SESSION_SECRET, HMAC_SECRET, ENCRYPTION_KEY

# 3. Start infrastructure
docker compose up -d

# 4. Sync Prisma schema
npm run db:generate
npm run db:push

# 5. Optional: pull local models
ollama pull llama3.1
ollama pull mxbai-embed-large

# 6. Start development stack
npm run dev
```

Useful commands:

```bash
npm run dev          # Next.js dev server
npm run lint         # TypeScript/TS check (tsc --noEmit)
npm run type-check   # TypeScript/TS check
npm run test         # AutoClaw/agent unit tests
npm run build        # Production build
npm run db:studio    # Prisma Studio
```

## Project Areas

| Area | Path | Notes |
|---|---|---|
| Next.js app/UI | `app/` | App Router pages and API routes |
| Shared UI/components | `components/` | Reusable UI and feature components |
| Shared libs | `lib/` | Navigation, permissions, utilities, client helpers |
| Prisma schema | `prisma/schema.prisma` | PostgreSQL + pgVector data model |
| BullMQ workers | `workers/` | Agent/queue workers (`.js`) |
| Python backend plugin | `backend/plugin/` | FastAPI service (`/v1/*`, health, metrics) |
| OpenClaw config/skills | `.openclaw/` | Agent/skill/command definitions |
| Docs | `docs/` | Deployment, wiring, AI/chat, worker docs |
| Tests | `tests/` | AutoClaw and integration-oriented tests |

## Making Changes

1. Create a focused branch from `main`.
2. Keep changes small and explain the user impact.
3. Update docs when behavior, routes, env vars, schema, or operations change.
4. Add or update tests for logic changes when practical.
5. Do not commit generated secrets, local `.env` files, or sensitive data.

### Branch/PR Guidance

- Prefer descriptive branch names, e.g. `docs/root-governance` or `fix/hitl-approval-filter`.
- Open a pull request with:
  - problem statement
  - summary of changes
  - verification performed
  - screenshots for UI changes
  - migration/env follow-up notes (if any)

## Coding Standards

- Follow existing TypeScript/React/Next.js patterns in the touched area.
- Keep code readable; avoid unrelated refactors.
- Do not add comments unless requested or required for non-obvious safety/legal logic.
- Do not introduce secrets into code, tests, fixtures, or docs.
- Preserve security boundaries: auth, RBAC, tenant isolation, HITL approval gates, and audit logging.
- Treat uploaded documents and external content as untrusted input.

## Database and Schema Changes

For Prisma/schema changes:

```bash
npm run db:generate
npm run db:push      # local/dev schema sync
```

For migration-based workflows, use:

```bash
npm run db:migrate
```

Include schema impact and rollout notes in the PR.

## Validation Checklist

Before opening a PR, run what applies:

```bash
npm run lint
npm run type-check
npm run test
npm run build
```

If you cannot run a check, state why in the PR.

## Documentation Changes

When adding features or changing behavior, update the relevant docs:

- `README.md` for product/setup/architecture changes
- `docs/` for operational or subsystem details
- `.env.example` for environment variable changes
- `CHANGE_LOG.md` for user-visible changes

## Commit and Review Expectations

- Write clear commit messages.
- Keep commits reviewable.
- Be responsive to review feedback.
- Maintainers may request tests, docs, or safety adjustments before merge.

## Legal and Data Safety

LAW MATE is a legal AI platform. Contributions must not:

- fabricate citations or evidence-handling behavior;
- bypass human approval for high-impact actions;
- weaken tenant isolation or permission checks;
- log or expose confidential/privileged data.
