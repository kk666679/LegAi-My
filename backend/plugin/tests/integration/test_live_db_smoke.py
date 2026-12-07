import json
import os

import pytest
from sqlalchemy import text

# Live integration test - requires DATABASE/ORM env from .env.local and reachable DB.
pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_live_legal_platform_smoke():
    if not (os.getenv("ORM_POSTGRES_URL") or os.getenv("ORM_PRISMA_DATABASE_URL") or os.getenv("DATABASE_URL") or os.path.exists(".env.local")):
        pytest.skip("No live DB env configured")
    from app.core.db import get_sessionmaker
    from app.services.agents import AgentService

    sm = get_sessionmaker()
    async with sm() as session:
        matter = (await session.execute(text("SELECT id FROM legal_platform.matters LIMIT 1"))).scalar_one()
        run = await AgentService.create_run(session, matter_id=matter, agent_type="legal-retrieve", goal=json.dumps({"query": "PDPA", "limit": 2}), user={"id": "pytest"})
        run_id = run.id
    try:
        async with sm() as session:
            run = await AgentService.execute_run(session, run_id)
            assert run.status == "completed"
            assert isinstance(run.result, dict)
            assert run.result.get("findings")
        async with sm() as session:
            steps = (await session.execute(text("SELECT count(*) FROM legal_platform.agent_steps WHERE run_id=CAST(:r AS uuid)"), {"r": str(run_id)})).scalar_one()
            audits = (await session.execute(text("SELECT count(*) FROM legal_platform.audit_events WHERE run_id=CAST(:r AS uuid)"), {"r": str(run_id)})).scalar_one()
            assert int(steps) >= 1
            assert int(audits) >= 1
    finally:
        try:
            async with sm() as session:
                await session.execute(text("DELETE FROM legal_platform.agent_steps WHERE run_id=CAST(:r AS uuid)"), {"r": str(run_id)})
                await session.execute(text("DELETE FROM legal_platform.audit_events WHERE run_id=CAST(:r AS uuid)"), {"r": str(run_id)})
                await session.execute(text("DELETE FROM legal_platform.agent_runs WHERE id=CAST(:r AS uuid)"), {"r": str(run_id)})
                await session.commit()
        except Exception:
            pass
        # Do not dispose the global engine here; other tests in the same process
        # may reuse the cached async engine/sessionmaker.
