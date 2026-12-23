from __future__ import annotations

import copy
from typing import Any

# Corrections are metadata-level; legal status/content still require AGC verification.
DOMAIN_MAP_CORRECTIONS: dict[tuple[str, int], dict[str, Any]] = {
    ("civil_litigation_evidence", 55): {
        "titleEn": "SUBORDINATE COURTS RULES ACT 1955",
        "titleMs": "AKTA KAEDAH-KAEDAH MAHKAMAH RENDAH 1955",
        "why": "Subordinate Courts Rules Act 1955 (procedure/rules; verify current applicability and amendments on AGC LOM).",
        "mappingStatus": "corrected_metadata",
    },
    ("ip_technology", 372): {
        "titleEn": "BANKING AND FINANCIAL INSTITUTIONS ACT 1989",
        "titleMs": "AKTA BANK DAN INSTITUSI-INSTITUSI KEWANGAN 1989",
        "why": "Banking and Financial Institutions Act 1989 (BAFIA) (historical/repealed context; verify repeal/savings on AGC LOM).",
        "mappingStatus": "corrected_metadata_wrong_prior_why",
    },
    ("contracts_commercial", 93): {
        "why": "Arbitration Act 1952 (repealed by Arbitration Act 2005 Act 646; historical reference only; verify on AGC LOM).",
        "mappingStatus": "historical_verified_repeal",
    },
    ("company_insolvency", 125): {
        "why": "Companies Act 1965 (historical/superseded context; verify repeal/successor linkage to Act 777 on AGC LOM).",
        "mappingStatus": "historical_status_needs_full_verification",
    },
    ("pdpa_privacy_cyber", 889): {
        "why": "Cybercrimes Act 2026 (royal assent 2026-12-01, published 2026-12-11; not yet in force per AGC LOM; verify commencement before reliance).",
        "mappingStatus": "verified_metadata_not_yet_in_force",
    },
}

PATENTS_ACT_291 = {
    "actNo": 291,
    "titleEn": "PATENTS ACT 1983",
    "titleMs": "AKTA PATEN 1983",
    "why": "Patents Act 1983 (patent protection/registration; verify in-force text/amendments on AGC LOM).",
    "sourceUrl": "https://lom.agc.gov.my/principal-act.php?type=original",
    "mappingStatus": "added_correct_patents_mapping",
}


def apply_domain_map_corrections(domain_map: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(domain_map)
    for dom in out.get("domains", []):
        dom_id = dom.get("id")
        acts = dom.get("actSeeds", [])
        for a in acts:
            key = (dom_id, a.get("actNo"))
            if key in DOMAIN_MAP_CORRECTIONS:
                a.update(DOMAIN_MAP_CORRECTIONS[key])
        if dom_id == "ip_technology":
            if not any(a.get("actNo") == 291 for a in acts):
                acts.append(PATENTS_ACT_291)
            for a in acts:
                if a.get("actNo") == 372:
                    a["mappingStatus"] = a.get("mappingStatus", "corrected_metadata") + "_needs_domain_review"
    out["totalActSeeds"] = sum(len(d.get("actSeeds", [])) for d in out.get("domains", []))
    out["domainCount"] = len(out.get("domains", []))
    out["correctionsApplied"] = True
    return out
