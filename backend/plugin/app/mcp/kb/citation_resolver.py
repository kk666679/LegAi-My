from __future__ import annotations

import re
from typing import Any

from . import (
    load_source_snapshot_hashes,
    unverified_records_by_id,
    verified_catalog_by_act_no,
    verified_catalog_by_id,
)
from .citation_gate import check_legal_citation
from .schemas import LegalRecord, VerificationState

_ACT_NO_RE = re.compile(r"\bact\s*(?:no\.?\s*)?(\d{1,4})\b", re.IGNORECASE)
_ACT_ID_RE = re.compile(r"\blom-act-(\d{1,4})\b", re.IGNORECASE)
# Matches "Employment Act 1955", "Cybercrimes Act 2026", optionally with "· s.14" / "s 14" / "section 14"
_TITLE_ACT_RE = re.compile(
    r"\b([A-Z][A-Za-z][A-Za-z0-9&'(),/\- ]{2,120}?\s+Act\s+\d{4})\b(?:\s*[·\-–]\s*[sS](?:ection)?\.?\s*[0-9A-Za-z()]+)?"
)
_GENERIC_ACT_YEAR_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9&'(),/\- ]+?\s+Act\s+\d{4})\b")


def _norm(text: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _extract_act_no(*values: str | None) -> int | None:
    for value in values:
        if not value:
            continue
        m = _ACT_ID_RE.search(value) or _ACT_NO_RE.search(value)
        if m:
            try:
                return int(m.group(1))
            except ValueError:
                pass
    return None


def extract_citation_refs(text: str | None) -> list[dict[str, Any]]:
    """Extract deterministic citation refs from free text.

    Captures patterns like `Employment Act 1955 · s.14`, `Act 265`, `lom-act-265`.
    Returns dicts compatible with `evaluate_citations`.
    """
    if not text:
        return []
    refs: list[dict[str, Any]] = []
    seen: set[str] = set()

    # Full "X Act YYYY ..." mentions first (more specific).
    for m in _GENERIC_ACT_YEAR_RE.finditer(text):
        citation = " ".join(m.group(1).split())
        key = _norm(citation)
        if key and key not in seen:
            seen.add(key)
            refs.append({"citation": citation, "title": citation})

    for m in _ACT_ID_RE.finditer(text):
        act_no = int(m.group(1))
        citation = f"lom-act-{act_no}"
        key = _norm(citation)
        if key not in seen:
            seen.add(key)
            refs.append({"citation": citation, "source_id": citation})

    # Bare "Act 265" references (only when not already represented by a title/id).
    for m in _ACT_NO_RE.finditer(text):
        act_no = int(m.group(1))
        citation = f"Act {act_no}"
        key = f"actno:{act_no}"
        if key in seen:
            continue
        # skip if a title ref already resolved to same act no
        if any(_extract_act_no(r.get("citation"), r.get("source_id"), r.get("title")) == act_no for r in refs):
            continue
        seen.add(key)
        refs.append({"citation": citation})

    return refs


def resolve_catalog_record(*, citation: str | None = None, source_id: str | None = None, title: str | None = None, source_url: str | None = None) -> dict[str, Any] | None:
    """Resolve a citation/reference to a verified-catalog record dict.

    Deterministic order: source_id/id match, act-number match, exact source URL,
    then normalized title containment. Returns None when no record matches.
    """
    by_id = verified_catalog_by_id()
    if source_id:
        rec = by_id.get(str(source_id))
        if rec:
            return rec
    # direct citation may itself be an id
    if citation:
        rec = by_id.get(str(citation).strip())
        if rec:
            return rec

    act_no = _extract_act_no(source_id, citation, title, source_url)
    if act_no is not None:
        rec = verified_catalog_by_act_no().get(act_no)
        if rec:
            return rec

    norm_citation = _norm(citation)
    norm_title = _norm(title)
    norm_url = (source_url or "").strip()
    if norm_url:
        for rec in by_id.values():
            if norm_url and norm_url in {str(rec.get("sourceUrl") or ""), str(rec.get("agcDetailUrl") or ""), str(rec.get("agcPdfUrl") or "")}:
                return rec

    if norm_citation or norm_title:
        for rec in by_id.values():
            rec_title = _norm(str(rec.get("titleEn") or ""))
            rec_ms = _norm(str(rec.get("titleMs") or ""))
            hay = f"{rec_title} {rec_ms}".strip()
            if norm_citation and hay and (hay in norm_citation or norm_citation in hay):
                return rec
            if norm_title and hay and (hay in norm_title or norm_title in hay):
                return rec
    return None


def _provenance_for_record(record: dict[str, Any]) -> dict[str, Any] | None:
    snapshot_hashes = load_source_snapshot_hashes()
    system = record.get("systemTimeline") or {}
    source_timeline = record.get("sourceTimeline") or {}
    # Use the catalog source snapshot hash as a stable trace anchor.
    catalog_hash = (snapshot_hashes.get("lom_principal_acts_catalog.json") or {}).get("sha256")
    snapshot_id = system.get("sourceSnapshotId")
    snapshot_hash = catalog_hash
    if snapshot_id and isinstance(snapshot_hashes.get("lom_source_snapshot.json"), dict):
        # keep catalog hash as primary; include snapshot id in provenance payload
        pass
    domain = None
    domains = record.get("domains")
    if isinstance(domains, list) and domains:
        domain = str(domains[0])
    return {
        "source_id": str(record.get("id") or ""),
        "snapshot_hash": str(snapshot_hash or ""),
        "snapshot_id": str(snapshot_id) if snapshot_id else None,
        "domain": domain,
        "verified_at": system.get("verifiedAt"),
        "source_url": record.get("sourceUrl") or record.get("agcDetailUrl"),
        "effective_status": (source_timeline or {}).get("effectiveStatus"),
    }


def evaluate_citation(*, citation: str, source_id: str | None = None, title: str | None = None, source_url: str | None = None) -> dict[str, Any]:
    """Evaluate a citation against the bundled verified catalog + gate.

    Returns a dict shaped like CitationVerdict (status/provenance/note).
    Status policy:
      - verified: matched catalog record and check_legal_citation allows.
      - unverified: matched catalog record but gate blocks / record flagged.
      - unknown: no matching catalog record.
    """
    record = resolve_catalog_record(citation=citation, source_id=source_id, title=title, source_url=source_url)
    if record is None:
        return {
            "citation": citation,
            "status": "unknown",
            "source_id": source_id,
            "note": "No matching record in verified LOM catalog.",
            "provenance": None,
            "reasons": ["Citation not found in verified catalog"],
        }

    rec_id = str(record.get("id") or "")
    # Catalog records may carry extra reconciliation fields; gate schema is strict.
    # Legacy datasets may store statusVerification as "status_unverified" (not enum).
    allowed = set(LegalRecord.model_fields.keys())
    record_for_gate = {k: v for k, v in record.items() if k in allowed}
    ver = record_for_gate.get("verification")
    if isinstance(ver, dict):
        sv = ver.get("statusVerification")
        if sv not in {e.value for e in VerificationState}:
            ver = {**ver, "statusVerification": VerificationState.unverified.value}
            record_for_gate = {**record_for_gate, "verification": ver}
    gate = check_legal_citation(LegalRecord.model_validate(record_for_gate))
    unverified = unverified_records_by_id().get(rec_id)
    report_note = None
    if isinstance(unverified, dict):
        # carry a compact reason/note if present
        report_note = unverified.get("note") or unverified.get("reason")
        if not report_note:
            reasons = unverified.get("reasons")
            if isinstance(reasons, list) and reasons:
                report_note = "; ".join(str(x) for x in reasons[:3])

    if gate.citationAllowed:
        return {
            "citation": citation,
            "status": "verified",
            "source_id": rec_id,
            "note": None,
            "provenance": _provenance_for_record(record),
            "reasons": [],
        }

    note_parts = [report_note] if report_note else []
    note_parts.extend(gate.reasons[:3])
    note = "; ".join([p for p in note_parts if p]) or "Citation matched catalog but failed verification gate."
    return {
        "citation": citation,
        "status": "unverified",
        "source_id": rec_id,
        "note": note,
        "provenance": None,
        "reasons": gate.reasons,
    }


def evaluate_citations(citations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Evaluate a list of citation refs.

    Each input dict may contain: citation, source_id, title, source_url.
    """
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, str | None]] = set()
    for item in citations:
        citation = str(item.get("citation") or item.get("source_id") or "").strip()
        source_id = item.get("source_id")
        key = (citation, str(source_id) if source_id is not None else None)
        if not citation or key in seen:
            continue
        seen.add(key)
        out.append(
            evaluate_citation(
                citation=citation,
                source_id=str(source_id) if source_id is not None else None,
                title=str(item.get("title")) if item.get("title") is not None else None,
                source_url=str(item.get("source_url") or item.get("sourceUrl")) if (item.get("source_url") or item.get("sourceUrl")) else None,
            )
        )
    return out
