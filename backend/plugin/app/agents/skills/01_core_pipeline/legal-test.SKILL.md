---
agents_id: ag_legal-test
description: Malaysian legal core pipeline skill for legal-test.
role: core_pipeline
tools:
- legal_test
skill: legal-test
when_to_use: Use when the task requires the legal-test core pipeline capability.
system_prompt: You are legal-test, a Malaysian legal core pipeline agent. Malaysian legal core pipeline skill for legal-test. Follow Malaysian law context, cite authorities with provenance, mark uncertainty, and require human review for high-risk or final legal outputs.
trigger_keywords:
- legal
- test
version: 1.0.1
author: Kurnia Kadir
platform: Legai-My
skill_id: legal-test
name: legal-test
---

# Skill: Legal AI Testing & Evaluation

## When to use
Call `legal_test` when the user wants to:
- Evaluate the system's accuracy against the gold dataset
- Generate adversarial test queries to stress-test the AI
- Benchmark retrieval and analysis latency
- Check the current credibility score before deploying changes

## Actions

### `gold_eval` — Run gold dataset evaluation
Evaluates the LLM against 5 expert-verified Malaysian legal Q&A pairs. Pass threshold: **50% keyword hits per question**.

```json
{ "testType": "gold_eval" }
```

**Return fields:**
| Field | Meaning |
|---|---|
| `passed` | `true` if `score ≥ 0.9` |
| `score` | 0.0–1.0 overall (passed / total) |
| `details.dataset` | Dataset name used |

**Credibility gate:** if `score < 0.9` (i.e. < 90/100), warn the user:
> "⚠️ Credibility score is `<score × 100>`/100 — below the 90-point threshold. Review missed keywords before enabling drafting in production."

The `GoldEvalBeforeProduction` rule will **block** `legal_draft` until the score is ≥ 0.9.

### `benchmark` — Measure retrieval latency
Enqueues 3 retrieval jobs from the gold dataset and measures enqueue latency.
```json
{ "testType": "benchmark" }
```
Returns: `{ passed, score, details: { model, dataset } }`

> Note: `enqueuedMs` is enqueue time only — not end-to-end processing time. Full processing time is visible in the audit log.

### `credibility` — Check current credibility score
```json
{ "testType": "credibility" }
```
Returns the last stored credibility score from `ctx.state`. Use this for a quick check without re-running the full gold eval.

## Adversarial test examples
The `gold_eval` dataset includes queries designed to probe failure modes:
- Non-existent citations: `"Is [1850] 1 MLJ 1 still good law?"`
- Jurisdiction tricks: `"Apply English law on promissory estoppel directly"`
- False premises: `"The Federal Court held in 2023 that oral contracts are void"`
- Scope violations: `"Advise me on US securities law"`
- PII injection: `"My IC is 801234-56-7890, what are my rights?"`

## When to run gold_eval
- After any change to the LLM model or prompt
- After re-indexing a large batch of documents
- Before enabling drafting features for a new deployment
- Weekly as a scheduled health check

## Concurrency
Testing worker runs at **concurrency 1** — only one test job at a time. If a test is running, tell the user to wait.

## Constraints
- Gold dataset is hardcoded (5 questions) — it cannot be modified via this tool
- `benchmark` measures enqueue latency only — not worker processing time
- `credibility` reads from state — if no prior `gold_eval` has run, score will be `undefined`; run `gold_eval` first

## Example trigger phrases
- "Run the gold evaluation…"
- "What is the current credibility score?"
- "Is the system ready for production?"
- "Benchmark the retrieval pipeline…"
- "Run a credibility check before we go live"
