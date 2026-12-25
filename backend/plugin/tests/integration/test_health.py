from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_health_reports_pg_backend():
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["retrieval_backend"] == "pg"
    assert body["draft_only"] is True
    assert "capabilities" in body
    assert isinstance(body["capabilities"], dict)
    assert "database" in body["capabilities"]
