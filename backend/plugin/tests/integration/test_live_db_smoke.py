import json
import os
import uuid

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
        matter = (await session.execute(text("SELECT id FROM legal_platform.matters LIMIT 1"))).scalar_one_or_none()
        created_matter = False
        if matter is None:
            matter = uuid.uuid4()
            await session.execute(
                text(
                    """
                    INSERT INTO legal_platform.matters
                      (id, title, jurisdiction, legal_system, language, status, meta, created_at, updated_at)
                    VALUES
                      (:id, :title, :jurisdiction, :legal_system, :language, :status, CAST(:meta AS jsonb), now(), now())
                    """
                ),
                {
                    "id": matter,
                    "title": "Live smoke test matter",
                    "jurisdiction": "MY",
                    "legal_system": "common_law",
                    "language": "en",
                    "status": "open",
                    "meta": "{}",
                },
            )
            await session.commit()
            created_matter = True
        run = await AgentService.create_run(session, matter_id=matter, agent_type="legal-retrieve", goal=json.dumps({"query": "PDPA", "limit": 2}), user={"id": "00000000-0000-0000-0000-000000000001", "role": "dev"})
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
                if created_matter:
                    await session.execute(text("DELETE FROM legal_platform.matters WHERE id=CAST(:m AS uuid)"), {"m": str(matter)})
                await session.commit()
        except Exception:
            pass
        # Do not dispose the global engine here; other tests in the same process
        # may reuse the cached async engine/sessionmaker.
