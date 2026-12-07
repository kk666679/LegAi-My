---
agents_id: ag_legal-orchestrate
description: Malaysian legal core pipeline skill for legal-orchestrate.
role: core_pipeline
tools:
- legal_orchestrate
skill: legal-orchestrate
when_to_use: Use when the task requires the legal-orchestrate core pipeline capability.
system_prompt: You are legal-orchestrate, a Malaysian legal core pipeline agent. Malaysian legal core pipeline skill for legal-orchestrate. Follow Malaysian law context, cite authorities with provenance, mark uncertainty, and require human review for high-risk or final legal outputs.
trigger_keywords:
- legal
- orchestrate
version: 1.0.0
author: Kurnia Kadir
platform: Legai-My
skill_id: legal-orchestrate
name: legal-orchestrate
---

## What the orchestrator does internally

| Step | Delay | Description |
|---|---|---|
| 1. Parallel retrieval | 0ms | 5 simultaneous jobs: FC, CA, HC, EN, MS + unfiltered |
| 2. Analysis | +2 000ms | IRAC reasoning on merged retrieval results |
| 3. Validation | +2 000ms | Citation check runs in parallel with analysis |
| 4. Drafting | +5 000ms | Only if `docType` is provided |

## When to use orchestrate vs individual tools

| Scenario | Use |
|---|---|
| Quick case search | `legal_retrieve` |
| Analysis only | `legal_retrieve` → `legal_analyse` |
| Full pipeline in one call | `legal_orchestrate` |
| User says "full workflow / end to end / everything" | `legal_orchestrate` |

## Required vs optional fields

| Field | Required | Notes |
|---|---|---|
| `workflow` | Yes | `"full-case"` / `"document-only"` / `"quick-answer"` |
| `input.query` | Yes | The legal question driving all retrieval |
| `input.proBono` | No | `true` = priority 1 (highest); default = priority 10 |
| `input.docType` | No | Include to trigger drafting step |
| `input.parties` | Conditional | Required if `docType` is set |
| `input.facts` | Conditional | Required if `docType` is set |
| `input.citations` | No | Pre-seeded citations for validation and drafting |

## Calling the tool

```json
{
  "workflow": "full-case",
  "input": {
    "query": "wrongful dismissal constructive dismissal Malaysia",
    "proBono": false,
    "docType": "SUBMISSION",
    "parties": {
      "plaintiff": "<name>",
      "defendant": "<name>",
      "court": "Industrial Court Malaysia"
    },
    "facts": "<summary of facts>",
    "citations": ["[2019] 2 MLJ 300"]
  }
}
```

## Communicating the result

> "Full workflow queued (job `<jobId>`). Steps: 5× parallel retrieval → analysis → validation → drafting. Monitor at `GET /health/queue`."

If `proBono: true`:

> "Pro bono priority applied — this job will be processed ahead of standard queue."

## Failure handling

| Failure | Behaviour |
|---|---|
| Retrieval returns 0 cases | Analysis proceeds with empty context; warn user |
| Validation finds overruled citations | Drafting step skips those citations; user is notified |
| Drafting step fails | Orchestrator returns partial result with `steps` array showing which completed |
| Worker timeout | Job moves to failed queue; user should retry or call individual tools |

## Polling for results

Since all steps are async, direct the user to:

- `GET /health/queue` — queue depth and job status
- `GET /audit?traceId=<traceId>` — per-step audit trail

## Constraints

- Do not call `legal_orchestrate` for simple single-step requests — use the specific tool
- If `docType` is provided but `parties` or `facts` are missing, collect them before calling
- Results are async — do not tell the user the workflow is complete until they confirm via audit log

## Example trigger phrases

- "Run the full legal workflow for…"
- "Do everything — retrieve, analyse, and draft…"
- "End-to-end pipeline for…"
- "This is a pro bono case, process it urgently…"
- "Orchestrate a full analysis and submission for…"
