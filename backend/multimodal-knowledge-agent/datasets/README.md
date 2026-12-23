# LawMate Repo-State Datasets

Generated: 2026-03-23
Source: workspace snapshot of `D:\Users\Kurnia\LegAi-My` (code/config inspected directly) plus official LOM (AGC) portal metadata.

## Files

### Root platform (Next.js / Prisma / BullMQ)
- `lawmate_repo_snapshot.json` — structured snapshot (stack, counts, workers, Prisma models, routes, key package versions, drift notes).
- `lawmate_repo_snapshot.csv` — flat key/value snapshot for quick filtering or spreadsheet use.

### Backend plugin (`backend/plugin`, Python / FastAPI / FastMCP)
- `lawmate_plugin_snapshot.json` — structured snapshot (stack, agent packages, MCP tools, services, core modules, API routes, datasets, drift notes).
- `lawmate_plugin_snapshot.csv` — flat key/value snapshot.

### Backend plugin agent datasets (`backend/plugin/app/agents/datasets`)
- `lawmate_plugin_agent_datasets_snapshot.json` — file-level inventory (sizes, JSON item counts, schema/purpose, totals, notes).
- `lawmate_plugin_agent_datasets_snapshot.csv` — flat file inventory.

### Laws of Malaysia (AGC) LOM seed source (primary legal source map)
- `lom_source_snapshot.json` / `.csv` — LOM portal entrypoints, counts, artifact pointers.
- `lom_principal_acts_catalog.json` / `.csv` — principal Acts catalog parsed from LOM (`actNo`, EN/MS titles, source URL). 888 acts (2026-03-23 parse).
- `lom_domain_seed_map.json` / `.csv` — curated domain-to-Act seed map for LawMate/LegAI domains (constitutional, contracts, civil/criminal procedure, employment, family, property/land, PDPA/cyber, IP, tax/finance, company/insolvency, admin/JR, public order).
- `lom_principal_acts_seed.jsonl` — JSONL seed records (one per Act + Federal Constitution) for indexing/RAG ingestion pipelines; includes `verificationRequired: true`.

## How this was derived

- Root package metadata: `package.json`
- Root data model: `prisma/schema.prisma` (`model` declarations)
- Root workers: `workers/*.js` (file names + header comments)
- Root routes: `app/legai/` and `app/legai/(dashboard)/` directory structure
- Plugin package/config: `backend/plugin/pyproject.toml`, `backend/plugin/README.md`
- Plugin API surface: `backend/plugin/app/main.py` route decorators
- Plugin modules: `backend/plugin/app/agents/`, `app/mcp/tools/`, `app/services/`, `app/core/`, `app/agents/datasets/`
- Plugin dataset details: `backend/plugin/app/agents/datasets/*` (file sizes + JSON item counts + README schema notes)
- LOM legal source: `https://lom.agc.gov.my/` (portal), `https://lom.agc.gov.my/principal-act.php?type=original` (principal Act listing parsed 2026-03-23)
- Platform context: `README.md`, `AGENTS.md`

## Observed drift (code vs docs)

- Root README states **12 BullMQ workers / 11 queues**; `workers/` contains **13** `.js` files (`ai-developer.js`, `legal-sandbox.js` present).
- Root README states **17 Prisma models**; `prisma/schema.prisma` defines **43** models.
- Root README states `/dashboard/*` frontend route; observed routes are under `/legai/*` (no top-level `app/dashboard` directory).
- Plugin README front matter reads like a Nemotron model card, but the codebase is a **FastAPI + FastMCP legal agent platform** (`legal-agents` v0.1.0, Python >=3.14).
- Root and plugin are parallel stacks (Next.js/Prisma/BullMQ/Ollama vs FastAPI/SQLAlchemy/pgai/Celery/MCP); integration boundaries must be explicit.

## LOM usage notes (important)

- LOM is the official AGC source; treat it as primary for Act identity/titles/entrypoints.
- The catalog is a seed/index map, not a substitute for the full in-force legal text. Agents must verify current text, amendments, commencement, and revision status on LOM before legal reliance.
- LOM pages use tokenized `processFile` links and encrypted table payloads; stable entrypoints and act numbers are stored for reproducible seeding.

These drift/verification notes are intentional dataset fields so agents can be evaluated on repo-state reconciliation and legal-source grounding, not just summarization.
