# LawMate (LegAi-My) Multimodal Knowledge Agent - Workspace Datasets

This folder contains evaluation-task artifacts and repo-state datasets for the `multimodal-knowledge-agent` in this workspace.

## What was added (2026-03-23)

`datasets/` (repo-state snapshots, derived from current workspace code/config):
- `lawmate_repo_snapshot.json` / `.csv` - root platform snapshot (Next.js/Prisma/BullMQ).
- `lawmate_plugin_snapshot.json` / `.csv` - `backend/plugin` snapshot (FastAPI/FastMCP/pgai/Celery legal-agents).
- `lawmate_plugin_agent_datasets_snapshot.json` / `.csv` - `backend/plugin/app/agents/datasets` file inventory (20 files, 5 JSON / 14 text / 1 md, 60399 bytes, 49 JSON items).
- `README.md` - dataset manifest and derivation notes.

LOM (Laws of Malaysia, AGC) primary legal seed source:
- `lom_source_snapshot.json` / `.csv` - LOM portal entrypoints + counts (official AGC source).
- `lom_principal_acts_catalog.json` / `.csv` - 888 principal Acts parsed from LOM (`actNo`, EN/MS titles, source URL).
- `lom_domain_seed_map.json` / `.csv` - curated domain-to-Act seed map (13 domains, 80 Act seeds + Federal Constitution).
- `lom_principal_acts_seed.jsonl` - JSONL seed records for indexing/RAG ingestion (889 records, `verificationRequired: true`).

`tasks/task_d4f2a8c1e6b9473a9c0d2e5f1a8b7c6d/` (root LawMate repo-audit task):
- `metadata.json`, `rubrics.json`
- `input/` - `repo_tree.txt`, `lawmate_repo_snapshot.json`, `lawmate_repo_snapshot.csv`, `dataset_manifest.md`

`tasks/task_b7e3c9a12d4f4e8b9a1c0d2e3f4a5b6c/` (backend/plugin integration-audit task):
- `metadata.json`, `rubrics.json`
- `input/` - `plugin_tree.txt`, `lawmate_plugin_snapshot.json`, `lawmate_plugin_snapshot.csv`, `dataset_manifest.md`

`tasks/task_c8f1d2e3a4b54c6d8e9f0a1b2c3d4e5f/` (backend/plugin agent-datasets audit task):
- `metadata.json`, `rubrics.json`
- `input/` - `agent_datasets_tree.txt`, `lawmate_plugin_agent_datasets_snapshot.json`, `lawmate_plugin_agent_datasets_snapshot.csv`, `dataset_manifest.md`

`tasks/task_e9a1b2c3d4e54f6a8b7c6d5e4f3a2b1c/` (LOM-grounded legal seed plan task):
- `metadata.json`, `rubrics.json`
- `input/` - `lom_inputs_tree.txt`, `lom_source_snapshot.json/.csv`, `lom_domain_seed_map.json/.csv`, `lom_principal_acts_catalog.csv`, `dataset_manifest.md`

## Snapshot source (current repo state)

Root platform:
- `package.json` (`lawmate@1.0.9`, Node `>=24`, Next 16 / React 19 / TS 7 / Prisma 7 / BullMQ / Ollama)
- `prisma/schema.prisma` (43 `model` declarations)
- `workers/*.js` (13 files)
- `app/legai/` and `app/legai/(dashboard)/` route structure

Backend plugin (`backend/plugin`):
- `pyproject.toml` (`legal-agents` v0.1.0, Python >=3.14, FastAPI/FastMCP/SQLAlchemy/pgvector/Celery/Redis)
- `app/main.py` (22 API routes)
- `app/agents/` (34 agent packages)
- `app/mcp/` (FastMCP server + 7 tool modules)
- `app/services/`, `app/core/`, `db/migrations/`
- `app/agents/datasets/` (20 files: 13 domain seed `.txt`, `sample-contracts.txt`, 5 JSON eval/use-case sets, README)

LOM legal source (primary):
- `https://lom.agc.gov.my/` (AGC Laws of Malaysia portal; official/authoritative)
- Parsed entrypoint: `https://lom.agc.gov.my/principal-act.php?type=original` (2026-03-23)

## Noted drift (code vs docs)

- Root README states 12 BullMQ workers / 11 queues; `workers/` contains 13 files.
- Root README states 17 Prisma models; schema defines 43 models.
- Root README states `/dashboard/*`; observed routes are under `/legai/*`.
- Plugin README front matter reads like a Nemotron model card, but code is a FastAPI+FastMCP legal-agent platform.
- Root and plugin are parallel stacks; integration boundaries must be explicit.

## LOM verification rule

LOM catalog/seed artifacts are source maps for indexing and evaluation. Before legal reliance, verify current Act text, amendments, commencement, and revision status on LOM.

The tasks are designed to test evidence-grounded reconciliation of these repo-state and legal-source facts.
