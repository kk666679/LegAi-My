from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.core.db import get_db
from app.core.security import current_user
from app.main import app

pytestmark = pytest.mark.integration


class _FakeSession:
    async def commit(self):
        return None
    async def refresh(self, _obj):
        return None


@pytest.fixture(autouse=True)
def _override_deps():
    async def _db():
        yield _FakeSession()
    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[current_user] = lambda: {"id": "00000000-0000-0000-0000-000000000001", "role": "dev"}
    yield
    app.dependency_overrides.clear()


def _matter_payload():
    now = datetime.now(UTC).isoformat()
    return {
        "id": str(uuid.uuid4()),
        "client_id": None,
        "client": None,
        "title": "Test Matter",
        "description": "Desc",
        "jurisdiction": "MY",
        "legal_system": "common_law",
        "language": "en",
        "status": "open",
        "matter_number": "M-TEST1234",
        "matter_type": "LITIGATION",
        "priority": "medium",
        "court": None,
        "case_number": None,
        "assigned_to": None,
        "deadline_at": None,
        "opened_at": now,
        "last_activity_at": now,
        "created_at": now,
        "updated_at": now,
        "meta": {},
        "matterNumber": "M-TEST1234",
        "matterType": "LITIGATION",
        "caseNumber": None,
        "assignedTo": None,
        "deadlineAt": None,
        "openedAt": now,
        "lastActivityAt": now,
        "clientId": None,
    }


def test_list_matters_shape(monkeypatch):
    from app.services.matters import MatterService

    async def _list(*args, **kwargs):
        return {"matters": [_matter_payload()], "next_cursor": None, "has_more": False, "total": 1}

    monkeypatch.setattr(MatterService, "list_matters", _list)
    client = TestClient(app)
    res = client.get("/v1/matters")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 1
    assert body["matters"][0]["matterNumber"] == "M-TEST1234"
    assert body["has_more"] is False


def test_get_matter_detail(monkeypatch):
    from app.services.matters import MatterService

    payload = _matter_payload()

    async def _get(*args, **kwargs):
        return payload

    monkeypatch.setattr(MatterService, "get_by_id_for_user", _get)
    client = TestClient(app)
    res = client.get(f"/v1/matters/{payload['id']}")
    assert res.status_code == 200
    assert res.json()["id"] == payload["id"]


def test_create_matter(monkeypatch):
    from app.services.matters import MatterService

    payload = _matter_payload()

    class _Obj:
        id = uuid.UUID(payload["id"])

    async def _create(*args, **kwargs):
        return _Obj()

    async def _get(*args, **kwargs):
        return payload

    monkeypatch.setattr(MatterService, "create", _create)
    monkeypatch.setattr(MatterService, "get_by_id_for_user", _get)
    client = TestClient(app)
    res = client.post("/v1/matters", json={"title": "Test Matter", "jurisdiction": "MY"})
    assert res.status_code == 201
    assert res.json()["title"] == "Test Matter"


def test_patch_matter(monkeypatch):
    from app.services.matters import MatterService

    payload = _matter_payload()
    payload["status"] = "active"

    async def _update(*args, **kwargs):
        return payload

    monkeypatch.setattr(MatterService, "update", _update)
    client = TestClient(app)
    res = client.patch(f"/v1/matters/{payload['id']}", json={"status": "active"})
    assert res.status_code == 200
    assert res.json()["status"] == "active"


def test_stats_and_attention(monkeypatch):
    from app.services.matters import MatterService

    async def _stats(*args, **kwargs):
        return {"total": 2, "by_status": {"open": 2}, "by_priority": {"medium": 2}, "by_type": {"LITIGATION": 2}}

    async def _attention(*args, **kwargs):
        return {"overdue": [], "deadline_soon": [], "pending_approvals": [], "high_risk": []}

    monkeypatch.setattr(MatterService, "stats", _stats)
    monkeypatch.setattr(MatterService, "attention_required", _attention)
    client = TestClient(app)

    stats = client.get("/v1/matters/stats")
    assert stats.status_code == 200
    assert stats.json()["total"] == 2

    attention = client.get("/v1/matters/attention")
    assert attention.status_code == 200
    assert attention.json()["deadline_soon"] == []


def test_timeline_and_alerts(monkeypatch):
    from app.services.matters import MatterService

    matter_id = str(uuid.uuid4())

    async def _timeline(*args, **kwargs):
        return [{"id": "evt-1", "matter_id": matter_id, "event_type": "matter.created", "title": "Matter created", "description": None, "event_date": datetime.now(UTC).isoformat(), "actor_id": "u1", "source": "audit", "metadata": {}}]

    async def _alerts(*args, **kwargs):
        return [{"id": "a1", "matter_id": matter_id, "title": "Deadline approaching", "description": None, "severity": "medium", "status": "open", "created_at": datetime.now(UTC).isoformat()}]

    monkeypatch.setattr(MatterService, "timeline", _timeline)
    monkeypatch.setattr(MatterService, "alerts", _alerts)
    client = TestClient(app)

    tl = client.get(f"/v1/matters/{matter_id}/timeline")
    assert tl.status_code == 200
    assert tl.json()[0]["event_type"] == "matter.created"

    alerts = client.get(f"/v1/matters/{matter_id}/alerts")
    assert alerts.status_code == 200
    assert alerts.json()[0]["severity"] == "medium"
