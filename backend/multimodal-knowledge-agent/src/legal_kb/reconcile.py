from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Known corrections based on AGC LOM reconciliation (metadata-level where verified).
# Evidence URLs are the official AGC pages cited in the design review; this module
# records them as verification references, not as proof of a live fetch in this run.
KNOWN_RECORD_FIXES: dict[int, dict[str, Any]] = {
    55: {
        "titleEn": "SUBORDINATE COURTS RULES ACT 1955",
        "domainFix": "Keep civil_litigation mapping; fix why to reflect Subordinate Courts Rules Act 1955 (not Oaths/Affirmations).",
        "sourceVerification": "verified",
        "statusVerification": "status_unverified",
        "contentVerification": "metadata_only",
        "verificationEvidence": [
            {
                "type": "agc_act_detail",
                "url": "https://lom.agc.gov.my/act-detail.php?act=55",
                "note": "AGC record confirms title/history; commencement/applicability still require full verification.",
            }
        ],
        "note": "AGC confirms title; prior why text was wrong.",
    },
    291: {
        "titleEn": "PATENTS ACT 1983",
        "sourceVerification": "verified",
        "statusVerification": "status_unverified",
        "contentVerification": "metadata_only",
        "verificationEvidence": [
            {
                "type": "agc_act_detail",
                "url": "https://lom.agc.gov.my/act-detail.php?act=291",
                "note": "Correct Act number for Patents Act 1983 is 291.",
            }
        ],
        "note": "Correct Act number for Patents Act 1983 is 291.",
    },
    372: {
        "titleEn": "BANKING AND FINANCIAL INSTITUTIONS ACT 1989",
        "domainFix": "Remove Patents Act 1983 why; map patents to Act 291. Act 372 is BAFIA (historical/repeal status requires verification).",
        "sourceVerification": "verified",
        "statusVerification": "status_unverified",
        "contentVerification": "metadata_only",
        "verificationEvidence": [
            {
                "type": "agc_principal_listing",
                "url": "https://lom.agc.gov.my/principal-act.php?type=original",
                "note": "AGC listing confirms BAFIA title; repeal/savings require verification.",
            }
        ],
        "note": "Title correct; prior why referenced Patents Act 1983.",
    },
    93: {
        "titleEn": "ARBITRATION ACT 1952",
        "sourceTimeline": {"effectiveStatus": "repealed"},
        "sourceVerification": "verified",
        "statusVerification": "verified",
        "contentVerification": "metadata_only",
        "verificationEvidence": [
            {
                "type": "agc_related_act",
                "url": "https://lom.agc.gov.my/act-detail.php?act=646",
                "note": "Arbitration Act 2005 (Act 646) repeals Act 93; retain as historical.",
            }
        ],
        "note": "Repealed by Arbitration Act 2005 (Act 646); retain as historical.",
    },
    125: {
        "titleEn": "COMPANIES ACT 1965",
        "sourceTimeline": {"effectiveStatus": "repealed"},
        "sourceVerification": "verified",
        "statusVerification": "status_unverified",
        "contentVerification": "metadata_only",
        "verificationEvidence": [
            {
                "type": "agc_act_detail",
                "url": "https://lom.agc.gov.my/act-detail.php?act=125",
                "note": "Historical Companies Act 1965 record; successor/repeal linkage to Act 777 needs explicit verification.",
            }
        ],
        "note": "Historical/superseded context; successor Companies Act 2016 (Act 777) requires explicit linkage verification.",
    },
    889: {
        "titleEn": "CYBERCRIMES ACT 2026",
        "sourceTimeline": {
            "royalAssentAt": "2026-12-01",
            "publishedAt": "2026-12-11",
            "commencedAt": None,
            "effectiveStatus": "not_yet",
            "commencementRemark": "Not yet in force (per AGC LOM record).",
        },
        "sourceVerification": "verified",
        "statusVerification": "verified",
        "contentVerification": "metadata_only",
        "verificationEvidence": [
            {
                "type": "agc_act_detail",
                "url": "https://lom.agc.gov.my/act-detail.php?act=889",
                "note": "AGC record confirms assent/publication dates and not-yet-in-force status.",
            }
        ],
        "note": "Dates/status verified against AGC LOM; provenance inconsistency vs 2026-03-23 snapshot must be recorded.",
    },
}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows


def normalize_seed_record(row: dict[str, Any], *, snapshot_id: str) -> dict[str, Any]:
    act_no = row.get("actNo")
    fix = KNOWN_RECORD_FIXES.get(act_no, {})
    st = {
        "royalAssentAt": None,
        "publishedAt": None,
        "commencedAt": None,
        "effectiveStatus": "status_unverified",
        "amendmentHistory": [],
        "revisionVersion": None,
        "commencementRemark": None,
        "territorialScope": None,
    }
    st.update(fix.get("sourceTimeline", {}))
    return {
        "id": row.get("id"),
        "actNo": act_no,
        "titleEn": row.get("titleEn"),
        "titleMs": row.get("titleMs"),
        "jurisdiction": row.get("jurisdiction", "Malaysia"),
        "source": row.get("source", "LOM_AGC"),
        "sourceUrl": row.get("sourceUrl"),
        "sourceTimeline": st,
        "systemTimeline": {
            "retrievedAt": None,
            "sourceSnapshotId": snapshot_id,
            "verifiedAt": None,
            "verifiedBy": None,
            "indexedAt": None,
            "embeddingModel": None,
            "contentHash": None,
        },
        "verification": {
            "sourceVerification": fix.get("sourceVerification", "unverified"),
            "contentVerification": fix.get("contentVerification", "metadata_only"),
            "statusVerification": fix.get("statusVerification", "unverified"),
            "verificationRequired": bool(row.get("verificationRequired", True)),
        },
        "verificationEvidence": fix.get("verificationEvidence", []),
        "domains": [],
        "legacy": {
            "shortDescriptionEn": row.get("shortDescriptionEn"),
            "category": row.get("category"),
            "status": row.get("status"),
            "text": row.get("text"),
        },
    }


def build_verification_manifest(normalized: list[dict[str, Any]], *, snapshot_id: str) -> dict[str, Any]:
    total = len(normalized)
    verified_source = sum(1 for r in normalized if r["verification"]["sourceVerification"] == "verified")
    verified_status = sum(1 for r in normalized if r["verification"]["statusVerification"] == "verified")
    verified_content = sum(1 for r in normalized if r["verification"]["contentVerification"] == "verified")
    return {
        "manifestVersion": 1,
        "sourceSnapshotId": snapshot_id,
        "totalRecords": total,
        "counts": {
            "sourceVerified": verified_source,
            "sourceUnverified": total - verified_source,
            "statusVerified": verified_status,
            "statusUnverified": total - verified_status,
            "contentVerified": verified_content,
            "contentMetadataOnlyOrUnverified": total - verified_content,
        },
        "policy": {
            "noCurrentLawCitationUnless": [
                "sourceVerification==verified",
                "contentVerification==verified",
                "statusVerification==verified",
                "verificationFresh",
                "commencement/effective status proven for requested date/scope",
            ],
            "unknownCommencement": "preserve as status_unverified/unknown; do not infer not_in_force",
        },
        "records": [
            {
                "id": r["id"],
                "actNo": r["actNo"],
                "sourceUrl": r.get("sourceUrl"),
                "sourceVerification": r["verification"]["sourceVerification"],
                "statusVerification": r["verification"]["statusVerification"],
                "contentVerification": r["verification"]["contentVerification"],
                "effectiveStatus": r["sourceTimeline"]["effectiveStatus"],
                "lastVerifiedAt": r["systemTimeline"]["verifiedAt"],
                "sourceSnapshotId": r["systemTimeline"]["sourceSnapshotId"],
                "verificationEvidence": r.get("verificationEvidence", []),
            }
            for r in normalized
        ],
    }


def audit_domain_map(domain_map: dict[str, Any]) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for dom in domain_map.get("domains", []):
        dom_id = dom.get("id")
        for a in dom.get("actSeeds", []):
            act_no = a.get("actNo")
            key = (str(dom_id), int(act_no))
            if key in seen:
                issues.append({"type": "duplicate_mapping", "domain": dom_id, "actNo": act_no})
            seen.add(key)
            why = (a.get("why") or "").strip()
            title = (a.get("titleEn") or "").strip()
            if act_no == 55 and "Oaths and Affirmations" in why:
                issues.append({"type": "wrong_why", "domain": dom_id, "actNo": act_no, "why": why, "expected": "Subordinate Courts Rules Act 1955"})
            if act_no == 372 and "Patents Act 1983" in why:
                issues.append({"type": "wrong_why", "domain": dom_id, "actNo": act_no, "why": why, "expected": "Banking and Financial Institutions Act 1989 (BAFIA); patents is Act 291"})
            if act_no == 291 and "Patents" not in why and "Patents" not in title:
                issues.append({"type": "suspicious_mapping", "domain": dom_id, "actNo": act_no, "why": why})
            if act_no == 889:
                issues.append({"type": "provenance_check", "domain": dom_id, "actNo": act_no, "why": why, "note": "Verify not-yet-in-force status and snapshot-date inconsistency."})
            if act_no in (93, 125):
                issues.append({"type": "legacy_status_check", "domain": dom_id, "actNo": act_no, "why": why})
    return issues


def build_report(seed_rows: list[dict[str, Any]], domain_map: dict[str, Any]) -> dict[str, Any]:
    ids = [r.get("id") for r in seed_rows]
    act_nos = [r.get("actNo") for r in seed_rows if r.get("actNo") is not None]
    from collections import Counter

    dup_ids = [k for k, v in Counter(ids).items() if v > 1]
    dup_acts = [k for k, v in Counter(act_nos).items() if v > 1]
    issues = audit_domain_map(domain_map)
    return {
        "totalRecords": len(seed_rows),
        "uniqueIds": len(set(ids)),
        "duplicateIds": dup_ids,
        "uniqueActNos": len(set(act_nos)),
        "duplicateActNos": dup_acts,
        "domainCount": domain_map.get("domainCount"),
        "declaredActSeeds": domain_map.get("totalActSeeds"),
        "mappingIssueCount": len(issues),
        "mappingIssues": issues,
        "knownFixes": {str(k): v for k, v in KNOWN_RECORD_FIXES.items()},
    }
