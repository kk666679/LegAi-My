---
title: LOM Sync & Law Maintenance
id: lom-sync
order: 10
---

# LOM (Laws of Malaysia) Sync

Scripts under `scripts/lom-*.mjs` keep the local LOM corpus in sync. The sync is one-way (source → local dataset/state) and intended to be repeatable.

## Current Scripts (root `package.json`)

| Script | Purpose |
|---|---|
| `npm run lom:sync` | Sync all/default LOM records |
| `npm run lom:sync:principal` | Principal Acts |
| `npm run lom:sync:amendments` | Amendment Acts |
| `npm run lom:sync:pu-a` | PU(A) |
| `npm run lom:sync:pu-b` | PU(B) |
| `npm run lom:sync:constitution` | Federal Constitution |
| `npm run lom:index` | Alias for `lom:sync` |
| `npm run lom:health` | LOM health check (`scripts/lom-health.mjs`) |

## Flow

```mermaid
flowchart LR
    Cmd["npm run lom:sync*"] --> Script["scripts/lom-sync.mjs"]
    Script --> Catalog[".autoclaw/datasets/lom/catalog.jsonl"]
    Catalog --> State[".autoclaw/datasets/lom/last-sync.json"]
    State --> Health["npm run lom:health"]
    Health --> Report["Console health/status output"]
```

---

## Quick reference

| Script | Purpose |
|--------|---------|
| `npm run lom:sync` | Sync all LOM sections |
| `npm run lom:sync:principal` | Principal Acts only |
| `npm run lom:sync:amendments` | Amendment Acts |
| `npm run lom:sync:pu-a` | Perintah Undang-Undang (PU(A)) |
| `npm run lom:sync:pu-b` | Perintah Undang-Undang (PU(B)) |
| `npm run lom:sync:constitution` | Federal Constitution |
| `npm run lom:index` | Alias for `lom:sync` — also reindexes the vector store |
| `npm run lom:validate` | Run citation-validator unit tests |
| `npm run lom:monitor` | Run sync across all sources (monitoring mode) |
| `npm run lom:health` | Print corpus health summary (counts, last sync, drift) |

---

## Typical Workflow

```bash
# 1. Sync statutes/corpus records
npm run lom:sync

# 2. Check status
npm run lom:health
```

## Notes

- `lom:index` is currently an alias to `lom:sync` in `package.json`.
- Some older docs mention `lom:validate` / `lom:monitor`; those scripts are not defined in the current root `package.json`.
- For database/index operations outside LOM sync, see [deployment.md](./deployment.md).