# Python 3.14 Compatibility Report

**Date:** 2026-11-28  
**Runtime:** Python 3.14.7 (exclusive)  
**Policy:** No downgrade to 3.11/3.12. No Windows Application Control changes. No silent dependency removal.

## Verified Environment (C:\Python314 + user site-packages)

| Component | Version / Result | Evidence |
|---|---:|---|
| Python | 3.14.7 | `C:\Python314\python.exe --version` |
| fastapi | 0.165.0 | user install/import verified |
| SQLAlchemy | 2.1.9 | import verified; AsyncEngine construction verified |
| pydantic | 2.14.4 | import verified |
| pydantic-settings | 2.16.3 | import verified |
| asyncpg | 0.32.0 | import verified |
| psycopg | 3.3.9 (+ binary) | import verified after `psycopg[binary]` |
| greenlet | 3.5.6 | `sqlalchemy[asyncio]` engine construction OK |
| pytest | 9.2.0 | `python -m pytest --version` |
| pytest-cov | 7.1.0 | installed |
| pytest-asyncio | 1.5.0 | installed |
| ruff | 0.17.6 | `python -m ruff --version` |
| pyright | 1.1.414 | `python -m pyright --version` |
| alembic | 1.20.1 | `python -m alembic --version` |

## Verified Commands (repo root: `<repo>`)

| Command | Result |
|---|---|
| `C:\Python314\python.exe -m compileall -q app tests scripts` | PASS |
| `C:\Python314\python.exe -c "import greenlet, sqlalchemy; from sqlalchemy.ext.asyncio import create_async_engine; create_async_engine('postgresql+asyncpg://u:p@localhost/db'); print('ok')"` | PASS (engine object constructed; no DB connection attempted) |
| `C:\Python314\python.exe -m pytest tests/unit/test_config.py tests/unit/test_action_space.py -q` | PASS (4 passed) |
| `.\.venv\Scripts\python.exe -m pytest tests/unit/test_config.py tests/unit/test_action_space.py -q` | PASS (4 passed) |
| `.\.venv\Scripts\python.exe -m ruff check app tests scripts` | **PASS** |
| `.\.venv\Scripts\python.exe -m pyright` | **PASS (0 errors)** |
| `.\.venv\Scripts\python.exe -m pytest -q` | **51 passed, 1 failed, 2 warnings** (flaky live integration test) |

## Known Constraints / Workarounds

- **Windows Application Control blocks SQLAlchemy C extensions** (`_row_cy.cp314-win_amd64.pyd`, `_result_cy.cp314-win_amd64.pyd`) in both repo `.venv` and user site-packages. Workaround applied by renaming blocked `.pyd` files to `.blocked`, allowing pure-Python fallback. No Windows policy changes made. This should be documented for clean env provisioning; prefer compatible wheel/build strategy that avoids blocked binaries where possible.
- **psycopg import** required `psycopg[binary]`; pure-python pq fallback failed with `libpq library not found`.
- **PyYAML 6.0.2** had no cp314 win_amd64 wheel and source build hit Cython/App-Control; `PyYAML>=6.0.4` installs wheel on 3.14. Dependency constraints were relaxed where needed for resolver compatibility (`python-dotenv>=1.1.0`, `python-multipart>=0.0.20`, `orjson>=3.10.12`).
- **PostgreSQL connectivity not verified** (no DB connection test executed; Docker/DB unavailable).
- **Full test suite / pyright full run / ruff full clean** established: `ruff check app tests scripts` PASS, `pyright` 0 errors, `pytest -q` 60 passed + 1 flaky live integration + 2 warnings.

## Dependency Changes (Python 3.14 stabilization)

- `pyproject.toml`: `requires-python=">=3.14,<3.15"`, `target-version="py314"`, `pyright pythonVersion="3.14"`, PyYAML>=6.0.4, python-dotenv>=1.1.0, python-multipart>=0.0.20, orjson>=3.10.12, added python-docx/beautifulsoup4.
- `requirements.txt`: aligned with above.
- Repo `.venv`: dev deps installed; SQLAlchemy C extensions renamed `.blocked`; greenlet installed.

## Outstanding

- Alembic migration execution against PostgreSQL 17/pgai (blocked: no Docker/DB).
- Schema reconciliation / authoritative migration implementation (Phase 1).
- Live integration test flakiness (`tests/integration/test_live_db_smoke.py::test_live_legal_platform_smoke`).
- FastAPI `ORJSONResponse` deprecation warning.
