---
agents_id: ag_legal-validate
description: Malaysian legal core pipeline skill for legal-validate.
role: core_pipeline
tools:
- legal_validate
skill: legal-validate
when_to_use: Use when the task requires the legal-validate core pipeline capability.
system_prompt: You are legal-validate, a Malaysian legal core pipeline agent. Malaysian legal core pipeline skill for legal-validate. Follow Malaysian law context, cite authorities with provenance, mark uncertainty, and require human review for high-risk or final legal outputs.
trigger_keywords:
- legal
- validate
version: 1.0.1
author: Kurnia Kadir
platform: Legai-My
skill_id: legal-validate
name: legal-validate
---

# Skill: Malaysian Legal Citation Validation

## When to use
Call `legal_validate` when the user wants to:
- Check if a citation is valid or still good law
- Know if a case has been overruled, distinguished, followed, or applied
- Extract and validate all citations from a block of text
- Verify citations before drafting or filing a document

## Citation formats accepted
| Format | Example | Notes |
|---|---|---|
| MLJ (primary) | `[2020] 3 MLJ 100` | Malaysian Law Journal — preferred |
| CLJ | `[2019] 5 CLJ 200` | Current Law Journal — accepted, flagged |
| AMR | `[2018] 1 AMR 50` | All Malaysia Reports — accepted, flagged |
| MLJU | `[2021] MLJU 123` | Unreported — lower authority, flagged |

## Workflow

### Option A — Validate specific citations
```json
{ "citations": ["[2020] 3 MLJ 100", "[2018] 2 MLJ 55"] }
```

### Option B — Extract and validate from free text
```json
{ "citations": [] }
```
> Note: Pass the document text as the `citations` array populated by the caller after extraction, or ask the user to paste citations directly.

### Step 2 — Interpret the tier
| Tier | Colour | Status values | Action |
|---|---|---|---|
| `green` | 🟢 | `valid`, `applied`, `followed` | Safe to cite |
| `yellow` | 🟡 | `distinguished`, `questioned` | Use with caution — review distinguishing case |
| `red` | 🔴 | `overruled`, `invalid` | **Do not use** — find an alternative |

### Step 3 — Present results
For each citation show:
- Citation string
- `status` value
- `caseName` and `year`
- One-sentence judicial treatment summary
- Any later cases that cited it

## Batch validation
For documents with many citations, call with the full array in one request — the worker validates in parallel and returns a `summary` object:
```json
{
  "summary": { "total": 8, "valid": 6, "overruled": 1, "warning": 1 }
}
```
Always surface the `overruled` count prominently.

## Cache behaviour
Results are cached for 24 hours. If the user asks about a very recent judgment, note:
> "Results may be cached — if this is a judgment from the last 24 hours, the status may not yet be updated."

## Constraints
- If no citations are found in the input, ask the user to provide them directly
- Never mark a citation as valid without the tool confirming it — do not guess
- Block red-tier citations from being passed to `legal_draft`

## Example trigger phrases
- "Is [2020] 3 MLJ 100 still good law?"
- "Check these citations…"
- "Has this case been overruled?"
- "Validate the citations in this document…"
- "What is the judicial treatment of…"
