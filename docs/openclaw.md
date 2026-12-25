---
title: OpenClaw Integration
id: openclaw
order: 6
---

# OpenClaw Integration (Current Repo State)

This repo contains OpenClaw configuration and skill assets under `.openclaw/`, but OpenClaw runtime execution is separate from the Next.js/FastAPI processes.

## What Exists in This Repo

- `.openclaw/config.yml` — runtime/configuration metadata (ports, model routing, HITL, safety rules)
- `.openclaw/commands.yml` — slash-command to skill/workflow mapping
- `.openclaw/` subfolders (`skills/`, `tools/`, `agents/`, `workflows/`, etc.)

## What Is Not Present (or Not Verified by Repo Scripts)

- No root npm scripts for `openclaw`/`openclaw:gateway`
- No `.openclaw/index.js` entrypoint in the current directory listing
- No `.openclaw/clawhub.yml` / `.openclaw/openprose.yml` files detected at top-level

## Current Integration Model

```mermaid
flowchart TD
    User["Operator / channel user"] --> OC["OpenClaw runtime (external)"]
    OC --> Cfg[".openclaw/config.yml + commands.yml + skills/tools"]
    OC --> API["FastAPI /v1 or internal tool adapters"]
    API --> Q[("Redis/BullMQ")]
    Q --> W["workers/*.js"]
    W --> DB[("PostgreSQL + pgVector")]
    W --> LLM["Ollama / configured model provider"]
```

## Command Surface (from `.openclaw/commands.yml`)

Examples currently configured:

- `/find` -> `legal-retrieve`
- `/analyse` -> `legal-analyse`
- `/draft` -> `legal-draft`
- `/validate` -> `legal-validate`
- `/debate` -> `legal-debate`
- `/redact` -> `legal-privacy`
- `/index` -> `legal-index`
- `/run` -> `legal-orchestrate`
- `/sandbox` -> `legal-sandbox`
- `/audit` -> `legal-audit`
- `/review-contract` -> `legal-contract-review`
- `/status` -> `legal-monitor`
- `/help` -> `system-help`

## Safety / HITL Defaults (from config)

`.openclaw/config.yml` declares:

- Risk-based HITL (`L0` auto read/recommend through `L5` prohibited)
- Approval channel: `/legai/hitl`
- Safety constraints (no fabricated authorities, no cross-tenant leakage, no silent high-impact actions, citation requirements)

These are configuration declarations; actual enforcement depends on the runtime/services that execute the tools.

## Local Dev Note

If you use OpenClaw with this repo, run it as a separate process and point it at the same backend/Redis/Postgres environment used by the LAW MATE stack. Validate command behavior against the actual FastAPI routes and worker queues present in this codebase.
