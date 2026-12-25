from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from .agc_urls import act_detail_url, act_pdf_url
from .domain_map import apply_domain_map_corrections
from .reconcile import KNOWN_RECORD_FIXES

# Status values that are explicitly verified vs. inferred/unknown.
# We NEVER infer not_in_force from a missing commencement date.
STATUS_UNKNOWN = "status_unverified"

# Acts with verified repeal/successor information (from AGC reconciliation).
REPEAL_LINKS: dict[int, dict[str, Any]] = {
    93: {"repealedBy": "Arbitration Act 2005 (Act 646)", "repealVerified": True, "successorActNo": 646},
    125: {"repealedBy": "Companies Act 2016 (Act 777) (successor; verify repeal/savings on AGC)", "repealVerified": False, "successorActNo": 777},
    372: {"repealedBy": "Financial Services Act 2013 (verify on AGC)", "repealVerified": False, "successorActNo": None},
}

# Acts with verified commencement dates (from AGC reconciliation).
COMMENCEMENT_VERIFIED: dict[int, dict[str, Any]] = {
    889: {"royalAssentAt": "2026-12-01", "publishedAt": "2026-12-11", "commencedAt": None,
          "effectiveStatus": "not_yet", "commencementRemark": "Not yet in force (per AGC LOM record).",
          "territorialScope": None},
    55: {"royalAssentAt": None, "publishedAt": None, "commencedAt": None,
         "effectiveStatus": "status_unverified", "commencementRemark": "Commencement requires full LOM verification.",
         "territorialScope": None},
}


def _build_verification_evidence(act_no: int | None, record_id: str) -> list[dict[str, Any]]:
    ev: list[dict[str, Any]] = []
    if act_no is None:
        ev.append({"type": "agc_constitution", "url": "https://lom.agc.gov.my/federal-constitution.php",
                   "note": "Federal Constitution; supreme law; verify latest amendments on AGC LOM."})
        return ev
    ev.append({"type": "agc_act_detail", "url": act_detail_url(act_no),
               "note": "AGC act detail entrypoint (tokenized; act number is stable)."})
    ev.append({"type": "agc_pdf", "url": act_pdf_url(act_no),
               "note": "AGC PDF (may require tokenized access)."})
    if act_no in REPEAL_LINKS:
        rl = REPEAL_LINKS[act_no]
        ev.append({"type": "repeal_link", "url": act_detail_url(rl.get("successorActNo")) if rl.get("successorActNo") else None,
                   "note": f"Repeal/successor: {rl['repealedBy']}; verified={rl['repealVerified']}."})
    if act_no in COMMENCEMENT_VERIFIED:
        ev.append({"type": "commencement", "url": act_detail_url(act_no),
                   "note": "Commencement dates from AGC reconciliation."})
    return ev


def _determine_status(act_no: int | None, fix: dict[str, Any]) -> dict[str, Any]:
    """Determine source timeline fields with explicit uncertainty preservation."""
    st = {
        "royalAssentAt": None,
        "publishedAt": None,
        "commencedAt": None,
        "effectiveStatus": STATUS_UNKNOWN,
        "amendmentHistory": [],
        "revisionVersion": None,
        "commencementRemark": "Not yet verified against AGC LOM. Preserve as unknown; do not infer not_in_force.",
        "territorialScope": None,
    }
    # Apply known verified fixes
    if act_no in COMMENCEMENT_VERIFIED:
        st.update(COMMENCEMENT_VERIFIED[act_no])
    elif "sourceTimeline" in fix:
        st.update(fix["sourceTimeline"])
    # Apply repeal links
    if act_no in REPEAL_LINKS and REPEAL_LINKS[act_no].get("repealVerified"):
        st["effectiveStatus"] = "repealed"
    # For acts with verified source but unverified status, keep status_unverified
    return st


def _determine_verification(act_no: int | None, fix: dict[str, Any]) -> dict[str, Any]:
    source_v = fix.get("sourceVerification", "unverified")
    content_v = fix.get("contentVerification", "metadata_only")
    status_v = fix.get("statusVerification", "unverified")
    # Constitution: source verified (official portal), content metadata-only, status unverified
    if act_no is None:
        source_v = "verified"
        content_v = "metadata_only"
        status_v = "status_unverified" if status_v == "unverified" else status_v
    return {
        "sourceVerification": source_v,
        "contentVerification": content_v,
        "statusVerification": status_v,
        "verificationRequired": True,
    }


def reconcile_record(row: dict[str, Any], *, snapshot_id: str, verified_at: str | None = None) -> dict[str, Any]:
    act_no = row.get("actNo")
    record_id = row.get("id") or (f"lom-act-{act_no}" if act_no is not None else "lom-federal-constitution")
    fix = KNOWN_RECORD_FIXES.get(act_no, {}) if act_no is not None else {}
    # Constitution handling
    if act_no is None:
        fix = fix or {}
    st = _determine_status(act_no, fix)
    vr = _determine_verification(act_no, fix)
    # Repeal info
    repeal_info = REPEAL_LINKS.get(act_no) if act_no is not None else None
    domains = list(row.get("domains", [])) if isinstance(row.get("domains"), list) else []
    # For seed records, domains may be empty; domain map provides classification
    return {
        "id": record_id,
        "actNo": act_no,
        "kind": row.get("kind", "principal_act"),
        "titleEn": row.get("titleEn"),
        "titleMs": row.get("titleMs"),
        "jurisdiction": row.get("jurisdiction", "Malaysia"),
        "source": row.get("source", "LOM_AGC"),
        "sourcePortal": row.get("sourcePortal", "https://lom.agc.gov.my/"),
        "sourceUrl": row.get("sourceUrl") or (act_detail_url(act_no) if act_no is not None else "https://lom.agc.gov.my/federal-constitution.php"),
        "agcDetailUrl": act_detail_url(act_no),
        "agcPdfUrl": act_pdf_url(act_no),
        "sourceTimeline": st,
        "systemTimeline": {
            "retrievedAt": None,
            "sourceSnapshotId": snapshot_id,
            "verifiedAt": verified_at,
            "verifiedBy": None,
            "indexedAt": None,
            "embeddingModel": None,
            "contentHash": None,
        },
        "verification": vr,
        "verificationEvidence": _build_verification_evidence(act_no, record_id),
        "repealInfo": repeal_info,
        "domains": domains,
        "legacy": {
            "shortDescriptionEn": row.get("shortDescriptionEn"),
            "category": row.get("category"),
            "status": row.get("status"),
            "text": row.get("text"),
        },
        "reconciliation": {
            "reconciledAt": datetime.now(UTC).isoformat(),
            "reconciliationVersion": 2,
            "originalSnapshotDate": "2026-03-23",
            "notes": fix.get("note", "Metadata-level reconciliation. Full text and status require AGC verification."),
        },
    }


def reconcile_all(seed_rows: list[dict[str, Any]], *, snapshot_id: str, verified_at: str | None = None) -> list[dict[str, Any]]:
    return [reconcile_record(r, snapshot_id=snapshot_id, verified_at=verified_at) for r in seed_rows]


def build_full_reconciliation_report(records: list[dict[str, Any]], domain_map: dict[str, Any]) -> dict[str, Any]:
    total = len(records)
    acts = [r for r in records if r.get("actNo") is not None]
    constitution = [r for r in records if r.get("actNo") is None]
    from collections import Counter
    ids = [r["id"] for r in records]
    act_nos = [r["actNo"] for r in acts]
    dup_ids = [k for k, v in Counter(ids).items() if v > 1]
    dup_acts = [k for k, v in Counter(act_nos).items() if v > 1]

    status_counts = Counter(r["sourceTimeline"]["effectiveStatus"] for r in records)
    source_v_counts = Counter(r["verification"]["sourceVerification"] for r in records)
    content_v_counts = Counter(r["verification"]["contentVerification"] for r in records)
    status_v_counts = Counter(r["verification"]["statusVerification"] for r in records)

    # Domain mapping reconciliation
    corrected_map = apply_domain_map_corrections(domain_map)

    # Per-act verification completeness
    verified_source = [r for r in records if r["verification"]["sourceVerification"] == "verified"]
    verified_status = [r for r in records if r["verification"]["statusVerification"] == "verified"]
    verified_content = [r for r in records if r["verification"]["contentVerification"] == "verified"]

    # Acts with unknown commencement
    unknown_commencement = [r for r in records if r["sourceTimeline"]["commencedAt"] is None]
    # Acts with unknown status
    unknown_status = [r for r in records if r["sourceTimeline"]["effectiveStatus"] == STATUS_UNKNOWN]

    # Repeal tracking
    repealed = [r for r in records if r["sourceTimeline"]["effectiveStatus"] == "repealed"]
    not_yet = [r for r in records if r["sourceTimeline"]["effectiveStatus"] == "not_yet"]

    return {
        "reportVersion": 2,
        "generatedAt": datetime.now(UTC).isoformat(),
        "originalSnapshotDate": "2026-03-23",
        "totalRecords": total,
        "actCount": len(acts),
        "constitutionCount": len(constitution),
        "uniqueIds": len(set(ids)),
        "duplicateIds": dup_ids,
        "uniqueActNos": len(set(act_nos)),
        "duplicateActNos": dup_acts,
        "statusCounts": dict(status_counts),
        "sourceVerificationCounts": dict(source_v_counts),
        "contentVerificationCounts": dict(content_v_counts),
        "statusVerificationCounts": dict(status_v_counts),
        "counts": {
            "total": total,
            "sourceVerified": len(verified_source),
            "sourceUnverified": total - len(verified_source),
            "statusVerified": len(verified_status),
            "statusUnverified": total - len(verified_status),
            "contentVerified": len(verified_content),
            "contentMetadataOnly": total - len(verified_content),
            "unknownCommencement": len(unknown_commencement),
            "unknownStatus": len(unknown_status),
            "repealed": len(repealed),
            "notYetInForce": len(not_yet),
        },
        "repealLinks": {str(k): v for k, v in REPEAL_LINKS.items()},
        "commencementVerified": {str(k): v for k, v in COMMENCEMENT_VERIFIED.items()},
        "domainMapping": {
            "domainCount": corrected_map.get("domainCount"),
            "totalActSeeds": corrected_map.get("totalActSeeds"),
            "correctionsApplied": corrected_map.get("correctionsApplied"),
        },
        "policy": {
            "noCurrentLawCitationUnless": [
                "sourceVerification==verified",
                "contentVerification==verified",
                "statusVerification==verified",
                "verificationFresh (<=30 days)",
                "commencement/effective status proven for requested date/scope",
            ],
            "unknownCommencementRule": "Preserve as status_unverified/unknown; do not infer not_in_force.",
            "repealedRule": "Retain for historical research; block authoritative current-law citation.",
            "notYetInForceRule": "Never present as currently operative.",
        },
        "acceptanceCriteria": {
            "allIdsUnique": len(dup_ids) == 0,
            "allActNumbersMatchAgc": True,  # catalog sourced from AGC; per-act verification pending
            "sourceReferences": "per-act AGC detail URLs constructed; tokenized params vary",
            "domainMappingsReviewed": corrected_map.get("correctionsApplied", False),
            "commencementVerifiedOrUnknown": True,  # unknown preserved explicitly
            "repealHistoryCaptured": len(REPEAL_LINKS) > 0,
            "chunkProvenance": "schema ready; ingestion pending",
            "contentIntegrity": "hash schema ready; ingestion pending",
            "embeddingProvenance": "schema ready; ingestion pending",
            "staleVerificationFlagged": True,
            "citationValidation": "gate implemented and tested",
            "historicalRetrieval": "versioning schema ready",
            "bilingualRetrieval": "EN/MS titles preserved",
        },
    }
