"""Bundled legal knowledge-base evidence chain (deterministic, no LLM).

This package is the runtime copy used by the MCP plugin. Source datasets live in
`kb/data/` and are loaded via the helpers below.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from . import citation_gate, domain_map, evidence, provenance, reconcile, schemas

DATA_DIR = Path(__file__).parent / "data"
VERIFIED_CATALOG_PATH = DATA_DIR / "lom_verified_catalog.json"
UNVERIFIED_RECORDS_PATH = DATA_DIR / "lom_unverified_records.json"
SOURCE_SNAPSHOT_HASHES_PATH = DATA_DIR / "source_snapshot_hashes.json"
VERIFIED_DOMAIN_MAP_PATH = DATA_DIR / "lom_verified_domain_map.json"


@lru_cache(maxsize=1)
def load_verified_catalog() -> list[dict[str, Any]]:
    """Load the verified LOM catalog (list of LegalRecord-shaped dicts)."""
    data = json.loads(VERIFIED_CATALOG_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("lom_verified_catalog.json must be a JSON list")
    return data


@lru_cache(maxsize=1)
def load_unverified_records() -> list[dict[str, Any]]:
    """Load reconciliation report rows for unverified/flagged LOM records."""
    data = json.loads(UNVERIFIED_RECORDS_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("lom_unverified_records.json must be a JSON list")
    return data


@lru_cache(maxsize=1)
def load_source_snapshot_hashes() -> dict[str, Any]:
    """Load source snapshot hashes used for provenance traceability."""
    data = json.loads(SOURCE_SNAPSHOT_HASHES_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("source_snapshot_hashes.json must be a JSON object")
    return data


@lru_cache(maxsize=1)
def load_verified_domain_map() -> dict[str, Any]:
    """Load the verified domain map (optional provenance context)."""
    data = json.loads(VERIFIED_DOMAIN_MAP_PATH.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("lom_verified_domain_map.json must be a JSON object")
    return data


@lru_cache(maxsize=1)
def verified_catalog_by_id() -> dict[str, dict[str, Any]]:
    """Index verified catalog records by record id."""
    return {str(r.get("id")): r for r in load_verified_catalog() if r.get("id")}


@lru_cache(maxsize=1)
def verified_catalog_by_act_no() -> dict[int, dict[str, Any]]:
    """Index verified catalog records by act number (non-null)."""
    out: dict[int, dict[str, Any]] = {}
    for r in load_verified_catalog():
        act_no = r.get("actNo")
        if isinstance(act_no, int):
            out[act_no] = r
    return out


@lru_cache(maxsize=1)
def unverified_records_by_id() -> dict[str, dict[str, Any]]:
    """Index unverified/report records by record id."""
    return {str(r.get("id")): r for r in load_unverified_records() if r.get("id")}


__all__ = [
    "DATA_DIR",
    "VERIFIED_CATALOG_PATH",
    "UNVERIFIED_RECORDS_PATH",
    "SOURCE_SNAPSHOT_HASHES_PATH",
    "VERIFIED_DOMAIN_MAP_PATH",
    "citation_gate",
    "domain_map",
    "evidence",
    "provenance",
    "reconcile",
    "schemas",
    "load_verified_catalog",
    "load_unverified_records",
    "load_source_snapshot_hashes",
    "load_verified_domain_map",
    "verified_catalog_by_id",
    "verified_catalog_by_act_no",
    "unverified_records_by_id",
]
