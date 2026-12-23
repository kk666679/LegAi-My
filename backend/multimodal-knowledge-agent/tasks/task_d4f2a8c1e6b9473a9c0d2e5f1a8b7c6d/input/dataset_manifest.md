# LawMate Repo-State Datasets

Generated: 2026-03-23
Source: workspace snapshot of `D:\Users\Kurnia\LegAi-My` (code/config inspected directly).

## Files

- `lawmate_repo_snapshot.json` — structured snapshot (stack, counts, workers, Prisma models, routes, key package versions, drift notes).
- `lawmate_repo_snapshot.csv` — flat key/value snapshot for quick filtering or spreadsheet use.

## How this was derived

- Package metadata: `package.json`
- Data model: `prisma/schema.prisma` (`model` declarations)
- Worker inventory: `workers/*.js` (file names + header comments)
- Routes: `app/legai/` and `app/legai/(dashboard)/` directory structure
- Platform context: `README.md`, `AGENTS.md`

## Observed drift (code vs README/AGENTS)

- README states **12 BullMQ workers / 11 queues**; `workers/` contains **13** `.js` files (`ai-developer.js`, `legal-sandbox.js` present).
- README states **17 Prisma models**; `prisma/schema.prisma` defines **43** models.
- README states `/dashboard/*` frontend route; observed routes are under `/legai/*` (plus API routes).

These drift notes are intentional dataset fields so agents can be evaluated on repo-state reconciliation, not just summarization.
