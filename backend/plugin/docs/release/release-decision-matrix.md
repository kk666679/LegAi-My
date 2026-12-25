# Release Remediation Matrix

**Project:** Legai-My / nemotron-3-super  
**Type:** Release-remediation (not general refactor)  
**Generated:** 2026-11-29T16:58:08+08:00  
**Commit:** 95510308dc4da2f343171ea196191138165eb8a1  
**Branch:** main (dirty working tree; evidence collected against working tree state)  
**Production decision:** **NOT APPROVED / NO PRODUCTION PROMOTION**

## Governance

- All infrastructure-dependent gates remain NOT VERIFIED unless reproducible runtime evidence is attached.
- Static checks/unit tests do **not** substitute for runtime evidence.
- Missing infrastructure-dependent tests are NOT VERIFIED, never silently passed.
- Each gate requires: timestamp, commit SHA, infra config/versions, commands, results, failure logs, reviewer approval.
- **Data safety:** no destructive migration/DB ops; never drop/rename/truncate/alter Prisma-owned public tables; do not drop or overwrite existing legal_platform.legal_chunk.embedding values.

## Deliverables

| Deliverable | Status | Artifact |
|---|---|---|
| Implementation (code/schema/config/CI) | IN_PROGRESS | `docs/release/implementation-report.md`; new scripts `scripts/backfill_embeddings.py`, `scripts/pgai_vectorizer_safe_setup.py`; compose/CI hardening; MCP/RBAC/agent wiring in working tree |
| Verification (real logs, machine-readable results) | PARTIAL | `docs/release/evidence/*.json`, `docs/release/evidence/*.log`, `docs/release/verification-report.md` |
| Release decision (signed PASS/FAIL/BLOCKED) | BLOCKED | This document + `docs/release/evidence/release-gate-matrix-2026-11-29.json` |

## Gate Matrix

| Gate | Priority | Status | Evidence | Reviewer | Notes |
|---|---|---:|---|---|---|
| P0 Inference/embeddings (TGI/Ollama live) | P0 | BLOCKED | evidence/provider-probe-2026-11-29.json | _pending_ | Local Ollama/TGI unreachable; cloud Ollama embed/chat 401/404 in tested paths. No live inference/embedding backfill proof. |
| P0 RLS cross-tenant isolation | P0 | BLOCKED | evidence/rls-smoke-static.log, db/tests/rls_smoke.sql, CI workflow | _pending_ | SQL smoke script and CI gate exist; not executed against disposable DB in this env (Docker unavailable). Live Prisma DB is read-only by policy for destructive test setup. |
| P0 pgai vectorizer/DiskANN lifecycle | P0 | BLOCKED | evidence/pgai-readonly-2026-11-29.json, scripts/run_pgai_e2e.py | _pending_ | Managed Prisma DB lacks `ai`/`vectorscale` Postgres extensions; existing legal_chunk.embedding conflicts with vectorizer-on-same-table strategy; no vectorizers configured; embeddings 0. No drop/overwrite performed. |
| P0 Phase 0 500-case eval + citation validity | P0 | BLOCKED | evidence/retrieval-eval-2026-11-29.json, `tests/data/`retrieval_golden.json | _pending_ | 197-query lexical eval executed; 500-case gate, citation-validity production gate, dense/hybrid live evidence not met. |
| P1 Domain agent runtime quality | P1 | BLOCKED | evidence/pytest-mcp-2026-11-29.log, evidence/agent-coverage-2026-11-29.json | _pending_ | 21 canonical domain IDs/20 generated packages wired; MCP 9 passed; live LLM/tool/retrieval/citation per-domain evaluation not run. |
| P1 Deployment E2E | P1 | BLOCKED | compose.yaml, evidence/docker-compose-config-2026-11-29.log | _pending_ | Docker unavailable locally; compose config/up not executed. |

## Static Verification (supporting evidence only)

| Check | Result | Evidence |
|---|---|---|
| 
uff check app tests scripts | PASS | evidence/ruff-2026-11-29.log |
| pyright (touched scope reported previously) / project checks | PASS (reported) | evidence/pyright-2026-11-29.log |
| pytest app/mcp/tests -q | PASS (9 passed) | evidence/pytest-mcp-2026-11-29.log |
| pytest -q full suite | FAIL/FLAKY (60 passed, 1 failed, 2 warnings) | evidence/pytest-full-2026-11-29.log |
| python -m compileall -q app | PASS | evidence/compileall-2026-11-29.log |

## Release Decision

**BLOCKED — NOT APPROVED for production promotion.**

Required before reconsideration: all P0/P1 gates pass with reproducible runtime evidence, no cross-tenant leakage, no invalid/fabricated citations in release-gating set, embedding/vectorizer lifecycle proven on dedicated pgai-capable Postgres, and full deployment E2E verified.
