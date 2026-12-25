# LAW MATE Pitch Deck (Working Draft)

## 1. Cover
**LAW MATE**  
Legal AI operating platform for Malaysian legal teams.  
Built with Next.js + FastAPI + PostgreSQL/pgVector + Redis/BullMQ + Ollama.

---

## 2. Problem
- Legal teams lose time on repetitive research, drafting, and document review.
- Malaysian legal context (BM/EN sources, local workflows, PDPA concerns) is underserved by generic tools.
- Firms need AI assistance with auditability and human approval, not uncontrolled automation.

---

## 3. Solution
LAW MATE provides a workspace for:
- Matter-centric research and RAG
- Drafting and document workflows
- Contract/review assistance
- HITL approval controls
- Audit-oriented agent operations

---

## 4. Product Flow (Current Direction)

```mermaid
flowchart LR
    U[Lawyer / legal ops] --> W[LAW MATE workspace]
    W --> P[/api/v1 proxy/]
    P --> B[FastAPI backend]
    B --> R[Retrieval + RAG + matter services]
    B --> Q[Redis/BullMQ jobs]
    Q --> X[Workers: retrieval/analysis/drafting/validation/audit...]
    R --> D[(Postgres + pgVector)]
    X --> D
    B --> W
    W --> H[HITL review / approval]
```

---

## 5. Why Now
- LLM tooling is mature enough for assistive legal workflows.
- Malaysian teams need localised, privacy-aware deployment options.
- Human-in-the-loop + auditability is becoming a baseline requirement.

---

## 6. Technical Moat (In Progress)
- Malaysia-focused legal workflow and corpus integration path
- Matter-scoped retrieval/RAG architecture
- Agent/worker modularity (retrieval, analysis, drafting, validation, audit)
- Local-model support (Ollama) for sensitive workloads

---

## 7. Status (Be Honest)
- Core platform scaffold and multiple modules exist in repo.
- FastAPI plugin + Next.js proxy + worker architecture are present.
- Some product claims/features remain partial and require validation/hardening.

---

## 8. Go-To-Market (Initial)
- Pilot with Malaysian SME-focused firms / in-house legal teams
- Start with research + drafting + document review workflows
- Expand to compliance/HITL/audit-heavy deployments

---

## 9. Business Model (Candidate)
- SaaS per seat / per workspace
- Usage-based AI add-ons
- Enterprise/on-prem support for regulated teams

---

## 10. Ask
- Pilot partners
- Feedback on workflows and compliance requirements
- Support for production hardening (security, evals, deployment)
