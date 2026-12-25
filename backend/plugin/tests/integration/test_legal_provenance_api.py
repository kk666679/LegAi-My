import os

import pytest

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_citation_check_persists_audit():
    if not os.path.exists(".env.local"):
        pytest.skip("No .env.local")
    from httpx import ASGITransport, AsyncClient

    from app.core.db import get_db, get_sessionmaker
    from app.core.security import current_user
    from app.main import app

    sm = get_sessionmaker()

    async def _db():
        async with sm() as session:
            yield session

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[current_user] = lambda: {"id": "00000000-0000-0000-0000-000000000001", "role": "dev", "email": "test@example.com"}

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "record": {
                "id": "lom-act-889",
                "actNo": 889,
                "sourceTimeline": {"effectiveStatus": "not_yet", "publishedAt": "2026-12-11", "commencedAt": None},
                "systemTimeline": {"verifiedAt": "2026-12-23T00:00:00Z", "sourceSnapshotId": "lom-original-2026-03-23"},
                "verification": {"sourceVerification": "verified", "contentVerification": "metadata_only", "statusVerification": "verified"},
            },
            "provision": "Section 1",
            "requestedDate": "2026-12-25",
        }
        res = await client.post("/v1/legal/citation-check", json=payload)
        assert res.status_code == 200, res.text
        body = res.json()
        assert body["ok"] is True
        data = body["data"]
        assert data["citationAllowed"] is False
        assert "Act not yet in force" in data["reasons"]
        assert data["effectiveStatus"] == "not_yet"

        citation_id = data["citationId"]
        res2 = await client.get(f"/v1/legal/citation-audits/{citation_id}")
        assert res2.status_code == 200
        audits = res2.json()["data"]
        assert len(audits) >= 1
        assert audits[0]["citationAllowed"] is False

    app.dependency_overrides.clear()
