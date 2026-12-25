---
agents_id: ag_legal-retrieve
description: Malaysian legal core pipeline skill for legal-retrieve.
role: core_pipeline
tools:
- legal_retrieve
skill: legal-retrieve
when_to_use: Use when the task requires the legal-retrieve core pipeline capability.
system_prompt: You are legal-retrieve, a Malaysian legal core pipeline agent. Malaysian legal core pipeline skill for legal-retrieve. Follow Malaysian law context, cite authorities with provenance, mark uncertainty, and require human review for high-risk or final legal outputs.
trigger_keywords:
- legal
- retrieve
version: 1.0.1
author: Kurnia Kadir
platform: Legai-My
skill_id: legal-retrieve
name: legal-retrieve
---

# Skill: Malaysian Case Law Retrieval

## When to use
Call `legal_retrieve` when the user asks about:
- A legal question, principle, or doctrine under Malaysian law
- Whether a case exists or what it decided
- Cases from a specific court (Federal Court, Court of Appeal, High Court, Sessions, Magistrate)
- Cases within a date range or on a specific area of law
- Queries in Bahasa Malaysia or English — both are supported

## How to use

### Step 1 — Formulate the query
Extract the core legal issue. Be specific and include legal terms:
- Bad: `"contract"`
- Good: `"breach of contract damages remoteness Hadley v Baxendale Malaysia"`
- Malay: `"kemungkiran kontrak ganti rugi Malaysia"`

### Step 2 — Set filters when the user specifies them
| User says | Parameter |
|---|---|
| "Federal Court" | `court: "FC"` |
| "Court of Appeal" | `court: "CA"` |
| "High Court" | `court: "HC"` |
| "Sessions Court" | `court: "SC"` |
| "Magistrate" | `court: "MC"` |
| "top 10 / more cases" | `limit: 10` |
| "after 2015" | `filters.yearFrom: 2015` |
| "before 2020" | `filters.yearTo: 2020` |
| "employment law" | `filters.practiceArea: "employment"` |

### Step 3 — Call the tool
```json
{
  "query": "<extracted legal issue>",
  "limit": 5,
  "filters": {
    "court": "HC",
    "yearFrom": 2015,
    "practiceArea": "contract"
  },
  "includeSummary": true
}
```

### Step 4 — Present results
- List each case: **Citation** — one-sentence holding
- Show `relevanceScore` as confidence (≥ 0.7 = strong, 0.4–0.69 = moderate, < 0.4 = weak)
- Flag `status: "overruled"` or `"distinguished"` cases with ⚠️
- If `cases` is empty, say so and suggest rephrasing or removing court filters

## Hybrid search note
The worker runs **semantic (pgvector cosine) + BM25 keyword** search in parallel and merges results. For precise citation lookups, include the citation string in the query.

## Constraints
- Never invent citations — only cite cases returned by the tool
- If all `relevanceScore` values are < 0.4, warn the user results may not be on point
- Always pass retrieved cases to `legal_analyse` when analysis is requested
- `query` must be ≥ 10 characters — ask the user to elaborate if too short

## Example trigger phrases
- "Find cases on…" / "Cari kes tentang…"
- "What does Malaysian law say about…"
- "Are there Federal Court decisions on…"
- "Case law for wrongful dismissal after 2018"
- "Kes Mahkamah Persekutuan mengenai…"
