from __future__ import annotations

from pathlib import Path

from scripts.backfill_embeddings import BackfillCheckpoint, _load_checkpoint, _save_checkpoint


def test_checkpoint_round_trip(tmp_path: Path):
    ckpt = tmp_path / "ckpt.json"
    data = BackfillCheckpoint(
        run_id="r1",
        matter_id="m1",
        legal_document_id=123,
        batch_size=16,
        last_chunk_id=42,
        processed=10,
        embedded=8,
        skipped=2,
        errors=["e1"],
        started_at=1.0,
        updated_at=2.0,
        completed=False,
    )
    _save_checkpoint(ckpt, data)
    loaded = _load_checkpoint(ckpt)
    assert loaded is not None
    assert loaded["run_id"] == "r1"
    assert loaded["last_chunk_id"] == 42
    assert loaded["embedded"] == 8
    assert loaded["completed"] is False


def test_load_checkpoint_missing(tmp_path: Path):
    assert _load_checkpoint(tmp_path / "missing.json") is None
