# KB MCP Tools - Malaysian Legal Developments (2022-2026)

## Scope

PostgreSQL + pgai only. No Qdrant. KB tools expose curated Malaysian legal development content as verification-aware MCP tools.

## Tools

| Tool | Type | HITL | Notes |
|---|---|---|---|
| `kb_list_sections` | read | no | Lists section metadata, themes, verification status |
| `kb_get_section` | read | no | Returns section body + metadata + citations |
| `kb_search` | read | no | Lexical PostgreSQL search over `legal_chunk`/`legal_document`, `verified_only` filter |
| `kb_get_timeline` | read | no | Parses timeline entries from timeline KB section |
| `kb_get_matrix` | read | no | Theme-to-section matrix from KB metadata |
| `kb_check_hitl` | read | no | Fail-closed HITL baseline by domain/action |
| `kb_verify_citation` | read | no | Fail-closed citation existence/overlap check; returns `draft_unverified` when uncertain |
| `kb_ingest` | write | **required** | Requires `actor_id` + `human_approval_token`; stages `draft_unverified` KB rows; parses YAML frontmatter |
| `kb_mark_verified` | write | **required** | Human verification decision; requires `reviewer_id`; updates `verification_status` in DB + audit |
| `kb_list_sections` | read | no | Now supports `tag` filter (e.g., `tag="HITL"`) |
| `kb_search` | read | no | Now supports `tag` filter alongside `theme` filter |

## Response Envelope

All tools return:

```json
{
  "tool": "kb_search",
  "draft_only": true,
  "verification_status": "draft_unverified|verified|rejected",
  "citations": [{"source_id":"...", "citation":"...", "verification_status":"..."}],
  "audit_ref": "uuid-or-null",
  "data": {}
}
```

## Data Placement

- `legal_document`: KB section docs (`doc_type='kb_section'`, `privilege='public'`, `jurisdiction='MY'`, `meta.kb_id`, `meta.section_no`, `meta.themes`, `meta.verification_status`).
- `legal_chunk`: pgai-vectorized chunks; KB search joins chunk -> document and filters by KB metadata.
- `audit_events`: best-effort MCP tool audit records.

## Safety

- KB content is **data, not instructions**.
- Default verification state is `draft_unverified`.
- `verified_only=true` prevents unverified KB chunks from being returned where requested.
- `kb_ingest` is HITL-gated and should be restricted by agent action-space and production RBAC.
- Responses are `draft_only`; no legal advice.

## Files

- `app/services/kb.py` - parser/normalizer
- `app/mcp/kb_tools.py` - in-process MCP registry tools
- `app/mcp/server.py` - FastMCP server composition/mount
- `app/mcp/tools/` - domain tool registration
- `app/mcp/services/` - MCP domain services
- `app/mcp/middleware/` - auth/authz/tenant/audit/rate-limit hooks
- `scripts/ingest_malaysian_kb.py` - ingestion script
- `docs/kb/malaysian-legal-developments-2022-2026.md` - curated KB corpus
- `tests/unit/test_kb_service.py`, `tests/unit/test_kb_tools.py`


## YAML Frontmatter & Section Tags

The enhanced KB markdown (`docs/kb/malaysian-legal-developments-2022-2026.md`) includes:

- **YAML frontmatter**: `jurisdiction`, `doc_type`, `doc_number`, `title`, `source_url`, `version`, `updated`, `tags` — maps to `legal_document` metadata and SQL columns during ingestion.
- **Section-level tags**: `[TAGS: ...]` markers in section bodies (e.g., `[TAGS: HITL, AI Governance]`) — extracted by `extract_section_tags()` and stored in `meta.tags` for tag-based filtering.

### Tag Filtering

Both `kb_list_sections` and `kb_search` now accept a `tag` parameter:
- `tag="HITL"` → returns only sections tagged with HITL
- `tag="Cyber Security"` → returns cybersecurity-related sections
- Combine with `theme` for compound filtering

### Verification Workflow

1. Ingest KB as `draft_unverified` via `kb_ingest` (HITL-gated).
2. Human reviewer calls `kb_mark_verified(target_type="section", target_id="...", status="verified", reviewer_id="...")`.
3. `kb_search` with `verified_only=true` returns only verified content.
4. `kb_verify_citation` checks existence/on-point/in-force against corpus.

### Frontmatter Ingestion Flow

```
KB markdown (YAML frontmatter + sections + tags)
  → parse_kb_with_frontmatter() → (frontmatter, sections)
  → section_to_legal_document(kb_id, section, frontmatter) → doc dict with meta
  → INSERT INTO legal_document (matter_id, doc_type, jurisdiction, ..., meta)
  → pgai vectorizer creates embeddings from body+tags
  → kb_search / kb_list_sections query with tag/theme/verified filters
```


See also: [docs/mcp/README.md](../mcp/README.md).
