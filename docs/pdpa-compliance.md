# PDPA Compliance Guide (Implementation-Aware)

LAW MATE is intended to support PDPA-aware workflows for Malaysian legal operations. This document describes the compliance-oriented mechanisms present in the repo/docs and the controls that must be configured operationally.

## Scope

- Applies to data processed through the LAW MATE app, API, workers, and local model workflows.
- Covers personal data in documents, prompts, audit logs, and case/matter records.
- This is an engineering/operations guide, not legal advice.

## Current Repo Signals

```mermaid
flowchart TD
    Input["User / document / prompt"] --> Privacy["Privacy/redaction worker<br/>workers/legal-privacy.js"]
    Input --> API["FastAPI / app flows"]
    API --> Audit["Audit logging / audit worker"]
    API --> DB[("PostgreSQL + pgVector")]
    Privacy --> DB
    Audit --> DB
    API --> HITL["HITL / approvals"]
    HITL --> Audit
    Policy["Policy/config<br/>.env + OpenClaw + RBAC"] --> API
    Policy --> Privacy
```

Repo artifacts related to PDPA/compliance:
- `workers/legal-privacy.js` (privacy worker)
- `workers/legal-audit.js` (audit worker)
- Prisma models for audit/consent/governance-related records (`AuditLog`, `UserConsent`, `AIGovernanceLog`, etc.)
- OpenClaw safety/HITL config in `.openclaw/config.yml`

## PDPA Principles (Operational Mapping)

| PDPA principle (practical) | LAW MATE implementation expectation | Evidence in repo/config |
|---|---|---|
| Consent / lawful processing | Capture and enforce user consent/preferences before sensitive processing | `UserConsent` model in Prisma schema; consent endpoints may exist in deployments/workflows |
| Notice / choice | Inform users what AI/features do with data; allow review/approval flows | UI/HITL routes, governance docs |
| Disclosure limitation | Limit access by role/tenant/matter and avoid cross-client leakage | RBAC + matter-scoped access patterns; OpenClaw safety rules |
| Security | Protect secrets, sessions, and stored data; restrict provider egress | env secrets, backend auth, local-model-first design |
| Retention / disposal | Support deletion/retention controls and legal hold constraints | audit/legal-hold related fields in schema/docs |
| Data integrity | Preserve traceable records and verification state | audit logs, provenance-oriented agent design |
| Access / correction | Provide controlled access to records and correction workflows | auth + matter/document APIs (role-scoped) |

## Engineering Controls to Maintain

- Keep `SESSION_SECRET`, `HMAC_SECRET`, and `ENCRYPTION_KEY` strong and private.
- Use least-privilege RBAC and matter-scoped authorization checks.
- Treat uploaded documents and external content as untrusted input.
- Do not send confidential/privileged data to external LLM providers unless explicitly approved and configured.
- Preserve audit trails for agent actions and human approvals.
- Redact/minimise PII before indexing or model calls where required.

## Data Handling Guidance

- **Local-first for sensitive workloads:** prefer Ollama/local inference for confidential/privileged matter data.
- **No secrets in logs:** avoid logging tokens, keys, raw prompts with sensitive content, or full documents.
- **Tenant isolation:** every query/action must remain scoped to the authorized org/matter/user.
- **Human review:** keep HITL gates for high-impact actions (draft release, external submissions, destructive actions).

## Verification Checklist

- [ ] `.env` secrets set and not committed
- [ ] RBAC and auth enforced on protected routes
- [ ] Audit logging enabled in deployed backend path
- [ ] Privacy/redaction worker running for PII-sensitive pipelines
- [ ] External model providers disabled for restricted data classes
- [ ] Backup/restore and retention process documented by operator

## Known Documentation Gap

Some previous PDPA docs in this repo described specific endpoints/commands (`/consent ...`, `GET /api/consent/:userId`) that are not clearly exposed by the current FastAPI plugin routes. Validate the actual deployed API/UI flows before treating those examples as production behavior.
