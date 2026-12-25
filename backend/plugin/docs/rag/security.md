# RAG Security

## Access control

- Matter endpoints use `require_matter_access` (RBAC) in `app/main.py`.
- Dev fallback user is allowed only in development settings; non-dev requires bearer token.
- Document status/delete/search/RAG query are matter-scoped by route and service queries.

## Data isolation

- PostgreSQL RLS is enabled/forced for `legal_platform.legal_document` and `legal_platform.legal_chunk` (baseline migration).
- Services set `SELECT set_config('app.matter_id', :mid, true)` before matter-scoped operations.

## Safety controls

- Citation gate fail-closed (`draft_only` on unverified citations / unavailable verifier).
- Prompt guardrails: retrieved/tool content treated as untrusted data; no fabricated citations.
- File deletion removes DB rows and best-effort local file.

## Remaining hardening

- Replace dev auth fallback with real user/tenant identity in production.
- Add end-to-end tests against live DB for RLS cross-matter denial.
- Add file size/type allowlist and malware scanning at upload boundary.
