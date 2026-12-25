from __future__ import annotations

import pytest

from app.core.config import Settings


def test_retrieval_backend_pg_only(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_BACKEND", "pg")
    s = Settings()
    assert s.retrieval_backend == "pg"


def test_retrieval_backend_rejects_qdrant(monkeypatch):
    monkeypatch.setenv("RETRIEVAL_BACKEND", "qdrant")
    with pytest.raises(Exception, match="retrieval_backend"):
        Settings()
