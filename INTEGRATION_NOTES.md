# Integration Notes — legal_kb evidence chain into MCP plugin

## Scope
Phase 1 inspection for integrating `multimodal-knowledge-agent/src/legal_kb/` into `backend/plugin/app/mcp/`.

## 1. Citation-check function in `citation_gate.py` (exact signature)

- File: `backend/multimodal-knowledge-agent/src/legal_kb/citation_gate.py`
- Function: `check_legal_citation`
- Signature:
  ```python
  def check_legal_citation(
      record: LegalRecord | dict[str, Any],
      requested_date: datetime | str | None = None,
      *,
      max_age: timedelta = MAX_VERIFICATION_AGE,   # timedelta(days=30)
      now: datetime | None = None,
  ) -> CitationCheckResult:
  ```
- Return type: `legal_kb.schemas.CitationCheckResult` (Pydantic, `extra="forbid"`):
  - `citationAllowed: bool`
  - `reasons: list[str]`
  - `effectiveStatus: str | None`
  - `sourceTimeline: SourceTimeline`
  - `systemTimeline: SystemTimeline`
- Behavior (deterministic, no LLM): blocks when source/content/status verification is not `verified`, when status is unknown/not_yet/repealed/partially_in_force for current-law citation, when verification is stale/missing, and when requested-date commencement cannot be proven.
- Important contract mismatch vs prompt pseudo-code: there is **no** `check_citations(result, verified_catalog)` function. The real function checks a single `LegalRecord` (or dict) against the gate rules; it does **not** read the verified catalog from disk and does **not** accept a research result envelope. Integration must adapt by: loading catalog, resolving each citation to a catalog record (or marking unknown), then calling `check_legal_citation` per resolved record.

## 2. Citation object shape: `schemas/research.py` vs. what `citation_gate.py` expects

### Current MCP research shape
- `plugin/app/mcp/schemas/research.py` defines only the input query model:
  ```python
  class ResearchQuery(BaseModel):
      query: str = Field(min_length=1)
      matter_id: str | None = None
      jurisdiction: str = "MY"
      limit: int = Field(default=10, ge=1, le=50)
  ```
  There is no research response model and no citation verdict model.
- `plugin/app/mcp/services/research_service.py` returns:
  ```python
  {"results": [dict(r) for r in rows], "count": len(rows), "draft_only": True}
  ```
  Each result row comes from SQL (`legal_chunk` JOIN `legal_document`) and contains: `id`, `document_id`, `content`, `source_id`, `citation`, `title`, `score`.
- `plugin/app/mcp/schemas/common.py` `MCPEnvelope.citations` is `list[dict[str, Any]]` (generic). Tools currently return plain dicts; the registry does not wrap them in `MCPEnvelope`.

### What `citation_gate.py` expects
- Input: a `LegalRecord` (or dict parseable as `LegalRecord`) with fields including `sourceTimeline`, `systemTimeline`, `verification` (`sourceVerification/contentVerification/statusVerification` as `VerificationState`), etc. See `legal_kb/schemas.py`.
- It does **not** accept a citation string. A citation string must first be resolved to a catalog `LegalRecord`.

### Mapping required for integration
- Research DB rows expose `citation` (string) and `source_id` (string). The verified LOM catalog (`datasets/verified/lom/lom_verified_catalog.json`) is a list of LegalRecord-shaped dicts keyed by `id` (`lom-act-<n>` / `lom-federal-constitution`), `actNo`, titles, `sourceUrl`, `agcDetailUrl`.
- Resolution strategy (deterministic): match by `source_id == record.id`; else match by normalized citation/title containing `Act <actNo>`/act number; else match by exact `sourceUrl`/`agcDetailUrl`. If no catalog record matches => `unknown`. If matched but record fails gate / is in unverified report => `unverified`/gate-driven verdict.
- The verified catalog carries `verification` states; most are `sourceVerification=verified`, `contentVerification=metadata_only`, `statusVerification` varies (`status_unverified` common). `check_legal_citation` will therefore return `citationAllowed=False` for metadata-only/unverified records — this is correct and must surface as `unverified` (not silently treated as verified).

## 3. Does `citation_gate.py` read the verified catalog from disk or take it as an argument?

- It takes a record as an argument. It does **not** read any file/disk catalog.
- Catalog/report data locations (source of truth in repo):
  - Verified catalog: `backend/multimodal-knowledge-agent/datasets/verified/lom/lom_verified_catalog.json` (JSON list, 889 records).
  - Unverified records: `backend/multimodal-knowledge-agent/datasets/reports/lom_unverified_records.json` (JSON list, 889 records currently; mirrors reconciliation output).
  - Source snapshot hashes: `backend/multimodal-knowledge-agent/datasets/reports/source_snapshot_hashes.json` (JSON dict with keys `lom_principal_acts_seed.jsonl`, `lom_domain_seed_map.json`, `lom_principal_acts_catalog.json`, `lom_source_snapshot.json`, each with `sha256`/`bytes`).
  - Verified domain map: `backend/multimodal-knowledge-agent/datasets/verified/lom/lom_verified_domain_map.json`.
- `legal_kb/__init__.py` currently exports no loader. Phase 2 must add `load_verified_catalog()` / `load_unverified_records()` (and a snapshot-hash loader for provenance).

## 4. How `audit.py` records events (function name, payload schema, sink)

- File: `plugin/app/mcp/middleware/audit.py`
- Class: `AuditMiddleware`
- Function:
  ```python
  async def emit(self, *, tool: str, ok: bool, actor_id: str | None, matter_id: str | None, details: dict[str, Any] | None = None) -> None
  ```
- Payload schema: keyword args `tool`, `ok`, `actor_id`, `matter_id`, `details` (free-form dict). No fixed Pydantic schema.
- Sink: structured log via `app.core.logging.get_logger(__name__)` -> `log.info("mcp_audit", tool=..., ok=..., actor_id=..., matter_id=..., details=...)`. It is best-effort (no DB write, no append-only table). There is no UPDATE/DELETE risk because there is no DB sink.
- Call sites: `registry.call()` emits audit on auth/rate-limit failure (`details={"error": ...}`), on tool timeout/error (`details={"error": ...}`), and on success (`details={"category": tool.category}`).
- Integration implication: citation-gate audit can be emitted either (a) as `details` enrichment on the existing success/failure audit path by extending middleware signature/call sites minimally, or (b) as an explicit `audit.emit(...)` call from the service with `tool="research.citation_gate"` / structured payload in `details`. Option (b) fits existing signature without changing registry call sites; the per-request counts go in `details`. The middleware is async; keep it async.

## Other relevant observations (for implementation)

- `registry.call()` passes the raw `args` dict to tool fn and returns result dict as-is. It already has `authentication/authorization/tenant_context/audit/rate_limit` hooks.
- `tenant_context.resolve()` extracts `matter_id/jurisdiction/actor_id` from payload; `registry.call()` resolves tenant but does not inject `tenant_id` into tool args. For audit payloads in services, tenant id may be unavailable unless passed through; use `matter_id`/actor context available in service args or add a small context carrier (prefer minimal change).
- `DraftingService.draft()` is a deterministic scaffold (no LLM) returning `draft_only/verification_status/outline/instruction_received`; it currently contains no citations. Integration adds deterministic citation extraction from instruction/citations arg and gates them.
- `kb_tools.py` (root) is a backward-compat re-export shim to `tools/kb_tools.py`; they are not distinct implementations. **Phase 7 rename skipped** (kept shim as-is) to avoid breaking existing imports; this note records the reason.
- `lifecycle.py` had only startup/shutdown logging; Phase 7 adds `startup_check()` that fails fast when verified catalog or snapshot hash is missing.
- Existing tests use `pytest.mark.asyncio` and real in-process registry/service wiring; no DB required for drafting/registry tests. Research service test only checks registration.
- `__pycache__` files were tracked under `backend/multimodal-knowledge-agent/**/__pycache__`; purged from index and ignored via `.gitignore`.

## Phase 2-7 implementation notes

- Added runtime package `backend/plugin/app/mcp/kb/` (copy of `legal_kb` modules + `kb/data/*` JSON copies). `app.mcp.kb` exposes `load_verified_catalog()`, `load_unverified_records()`, `load_source_snapshot_hashes()`, and indexes.
- Added `app/mcp/kb/citation_resolver.py` as the deterministic adapter: resolves citation refs (source_id/id/Act number/title match) to catalog records, runs `check_legal_citation(record)`, and maps to verdicts `verified|unverified|unknown` with provenance for verified records.
- `check_legal_citation` is strict (`LegalRecord` extra=forbid) and blocks metadata-only content/status; resolver filters catalog dict to LegalRecord fields before validation. Verified-catalog records currently fail gate for metadata-only/status-unverified cases, so they surface as `unverified` (with reasons) rather than `verified` — this matches "fail closed" safety.
- Research/drafting services emit `audit.emit(tool=..., action=...citation_gate, details={...counts...})` (async, existing sink). Registry now re-raises typed `MCPError` subclasses (e.g. `UnverifiedAnswerError`) without wrapping.
- Drafting sets `requires_human_approval=True` when any citation is unknown or unverified (and refuses all-unknown).
