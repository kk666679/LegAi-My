from __future__ import annotations

import io
import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.db import get_db
from app.core.security import current_user


class _FakeSession:
    async def commit(self):
        return None

    async def refresh(self, _obj):
        return None

    async def rollback(self):
        return None

    async def execute(self, *args, **kwargs):
        class _R:
            def scalar_one_or_none(self):
                return None

            def scalars(self):
                return self

            def all(self):
                return []

            def mappings(self):
                return self

            def first(self):
                return None

        return _R()

    def add(self, _obj):
        return None


@pytest.fixture(autouse=True)
def _override_deps():
    async def _db():
        yield _FakeSession()

    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[current_user] = lambda: {
        "id": "00000000-0000-0000-0000-000000000001",
        "role": "dev",
    }
    yield
    app.dependency_overrides.clear()


def _doc_payload(matter_id: str | None = None, doc_id: str | None = None):
    now = datetime.now(timezone.utc).isoformat()
    return {
        "id": doc_id or str(uuid.uuid4()),
        "matter_id": matter_id or str(uuid.uuid4()),
        "matterId": matter_id or str(uuid.uuid4()),
        "filename": "contract.pdf",
        "title": "contract.pdf",
        "content_type": "application/pdf",
        "doc_type": "contract",
        "docType": "contract",
        "jurisdiction": "MY",
        "language": "en",
        "privilege": "confidential",
        "in_force": True,
        "legal_document_id": 1,
        "created_at": now,
        "updated_at": now,
        "createdAt": now,
        "updatedAt": now,
        "status": "completed",
        "progress": 100,
        "error": None,
        "chunk_count": 3,
        "has_embeddings": True,
        "meta": {},
    }


def test_list_matter_documents(monkeypatch):
    from app.services.documents import DocumentService

    matter_id = str(uuid.uuid4())
    payload = _doc_payload(matter_id=matter_id)

    async def _list(*args, **kwargs):
        return [payload]

    monkeypatch.setattr(DocumentService, "list_by_matter", _list)
    client = TestClient(app)
    res = client.get(f"/v1/matters/{matter_id}/documents")
    assert res.status_code == 200
    body = res.json()
    assert body["count"] == 1
    assert body["documents"][0]["status"] == "completed"
    assert body["documents"][0]["matter_id"] == matter_id


def test_get_matter_document(monkeypatch):
    from app.services.documents import DocumentService

    matter_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    class _Rec:
        id = doc_id
        matter_id = matter_id
        filename = "contract.pdf"
        content_type = "application/pdf"
        storage_uri = "/tmp/secret"
        sha256 = "abc"
        doc_type = "contract"
        jurisdiction = "MY"
        language = "en"
        privilege = "confidential"
        in_force = True
        legal_document_id = 1
        created_at = now
        meta = {"status": "completed"}
    _Rec.matter_id = matter_id

    async def _get(*args, **kwargs):
        return _Rec()

    async def _status(*args, **kwargs):
        return {"status": "completed", "progress": 100, "error": None, "chunk_count": 2, "has_embeddings": True}

    monkeypatch.setattr(DocumentService, "get", _get)
    monkeypatch.setattr(DocumentService, "get_ingestion_status", _status)

    client = TestClient(app)
    res = client.get(f"/v1/matters/{matter_id}/documents/{doc_id}")
    assert res.status_code == 200
    body = res.json()
    assert body["filename"] == "contract.pdf"
    assert body["status"] == "completed"
    assert "storage_uri" not in body


def test_upload_document(monkeypatch):
    from app.services.documents import DocumentService

    matter_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    class _Rec:
        id = doc_id
        matter_id = matter_id
        filename = "upload.txt"
        content_type = "text/plain"
        storage_uri = "/tmp/secret"
        sha256 = "abc"
        doc_type = "other"
        jurisdiction = "MY"
        language = "en"
        privilege = "confidential"
        in_force = True
        legal_document_id = 2
        created_at = now
        meta = {}
    _Rec.matter_id = matter_id

    async def _ingest(*args, **kwargs):
        return _Rec()

    async def _status(*args, **kwargs):
        return {"status": "processing", "progress": 40, "error": None, "chunk_count": 0, "has_embeddings": False}

    monkeypatch.setattr(DocumentService, "ingest", _ingest)
    monkeypatch.setattr(DocumentService, "get_ingestion_status", _status)

    client = TestClient(app)
    res = client.post(
        f"/v1/matters/{matter_id}/documents",
        files={"file": ("upload.txt", io.BytesIO(b"hello world"), "text/plain")},
    )
    assert res.status_code == 202
    body = res.json()
    assert body["filename"] == "upload.txt"
    assert body["status"] == "processing"
    assert "storage_uri" not in body


def test_document_status(monkeypatch):
    from app.services.documents import DocumentService

    matter_id = uuid.uuid4()
    doc_id = uuid.uuid4()

    async def _status(*args, **kwargs):
        return {
            "id": str(doc_id),
            "matter_id": str(matter_id),
            "filename": "contract.pdf",
            "status": "processing",
            "progress": 75,
            "error": None,
            "chunk_count": 4,
            "has_embeddings": False,
        }

    monkeypatch.setattr(DocumentService, "get_ingestion_status", _status)
    client = TestClient(app)
    res = client.get(f"/v1/matters/{matter_id}/documents/{doc_id}/status")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "processing"
    assert body["progress"] == 75


def test_delete_document(monkeypatch):
    from app.services.documents import DocumentService

    matter_id = uuid.uuid4()
    doc_id = uuid.uuid4()

    async def _delete(*args, **kwargs):
        return True

    monkeypatch.setattr(DocumentService, "delete", _delete)
    client = TestClient(app)
    res = client.delete(f"/v1/matters/{matter_id}/documents/{doc_id}")
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] is True
    assert body["id"] == str(doc_id)


def test_delete_document_not_found(monkeypatch):
    from app.services.documents import DocumentService

    async def _delete(*args, **kwargs):
        return False

    monkeypatch.setattr(DocumentService, "delete", _delete)
    client = TestClient(app)
    res = client.delete(f"/v1/matters/{uuid.uuid4()}/documents/{uuid.uuid4()}")
    assert res.status_code == 404


def test_global_documents_list_scoped(monkeypatch):
    from app.services.documents import DocumentService
    from app.services.matters import MatterService

    matter_id = str(uuid.uuid4())
    doc_id = uuid.uuid4()
    now = datetime.now(timezone.utc)

    class _Rec:
        id = doc_id
        filename = "a.pdf"
        content_type = "application/pdf"
        doc_type = "contract"
        jurisdiction = "MY"
        language = "en"
        privilege = "confidential"
        in_force = True
        legal_document_id = 1
        created_at = now
        meta = {"status": "completed"}
    _Rec.matter_id = uuid.UUID(matter_id)

    class _Scalars:
        def all(self):
            return [_Rec()]

    class _Result:
        def scalars(self):
            return _Scalars()

    async def _visible(*args, **kwargs):
        return [uuid.UUID(matter_id)]

    async def _execute(*args, **kwargs):
        return _Result()

    async def _status(*args, **kwargs):
        return {"status": "completed", "progress": 100, "error": None, "chunk_count": 1, "has_embeddings": False}

    monkeypatch.setattr(MatterService, "_visible_matter_ids", _visible)
    monkeypatch.setattr(DocumentService, "get_ingestion_status", _status)

    # Patch session execute on the fake session instance via dependency override
    async def _db():
        s = _FakeSession()
        s.execute = _execute
        yield s

    app.dependency_overrides[get_db] = _db
    client = TestClient(app)
    res = client.get("/v1/documents")
    assert res.status_code == 200
    body = res.json()
    assert body["count"] == 1
    assert body["documents"][0]["matterId"] == matter_id
