---
title: Tools
id: tools
order: 1
---

# Tools (Current + Intended)

This page documents the tool/agent execution model as represented in the current repository.

## Current Code Reality

- Worker processes exist in `workers/` (BullMQ consumers).
- OpenClaw command mappings exist in `.openclaw/commands.yml`.
- The FastAPI plugin exposes agent-run endpoints (`/v1/matters/{matter_id}/agents/{agent_type}/run`, `/v1/agent-runs/{run_id}`) and other domain endpoints.
- The frontend `clients.ts` currently maps only a subset of agent operations (e.g. `agents.rag`, `agents.search/retrieve`, `agents.run`, `agents.runStatus`).

## Tool/Worker Map

| Tool/skill name (OpenClaw) | Queue / worker | Purpose | Status in repo |
|---|---|---|---|
| `legal_retrieve` / `legal-retrieve` | `legal-retrieval` | Retrieval / semantic search | Worker exists |
| `legal_analyse` / `legal-analyse` | `legal-analysis` | Legal analysis / IRAC-style reasoning | Worker exists |
| `legal_draft` / `legal-draft` | `legal-drafting` | Draft generation | Worker exists |
| `legal_validate` / `legal-validate` | `legal-validation` | Citation/validation checks | Worker exists |
| `legal_audit` / `legal-audit` | `legal-audit` | Audit/provenance logging tasks | Worker exists |
| `legal_orchestrate` / `legal-orchestrate` | `legal-orchestrator` | Workflow orchestration | Worker exists |
| `legal_privacy` / `legal-privacy` | `legal-privacy` | PII/privacy handling | Worker exists |
| `legal_debate` / `legal-debate` | `legal-debate` | Debate simulation | Worker exists |
| `legal_monitor` / `legal-monitor` | `legal-monitoring` | Monitoring/alerts | Worker exists |
| `legal_index` / `legal-index` | `legal-indexing` | Indexing/embeddings ingestion | Worker exists |
| `legal_test` / `legal-testing` | `legal-testing` | Testing/evaluation jobs | Worker exists |
| `legal_sandbox` / `legal-sandbox` | `legal-sandbox` | Isolated execution | Worker exists |
| `legal-contract-review` | (mapped in OpenClaw commands) | Contract review workflow | Command mapping exists; worker/file naming differs |

## Execution Paths

```mermaid
flowchart LR
    UI["UI / API caller"] --> API["FastAPI /v1"]
    API --> Q[("Redis/BullMQ")]
    Q --> W["workers/*.js"]
    W --> DB[("PostgreSQL + pgVector")]
    W --> LLM["Ollama / configured provider"]

    OC["OpenClaw (optional)"] --> API
    OC --> Q
```

## Frontend-Accessible Agent Calls (Current `clients.ts`)

`clients.ts` currently maps:

- `agents.search` / `agents.retrieve` -> `POST /v1/matters/{matterId}/search`
- `agents.rag` -> `POST /v1/matters/{matterId}/rag/query`
- `agents.run` / `agents.start` -> `POST /v1/matters/{matterId}/agents/{agentType}/run`
- `agents.runStatus` / `agents.getRun` / `agents.debateStatus` -> `GET /v1/agent-runs/{runId}`

Other tool-like operations may exist in backend/worker/OpenClaw layers but are not all exposed through the current frontend client mapping.

## Adding/Exposing a New Tool Safely

1. Implement/extend the worker or backend service.
2. Add/confirm queue wiring and payload schema.
3. Expose a FastAPI endpoint (if UI/API access is needed).
4. Map it in `app/api/v1` proxy-compatible path and `clients.ts` (if frontend needs it).
5. Update OpenClaw command/skill mappings (if used).
6. Document it here and in [workers-queues.md](./workers-queues.md).
