from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from legal_kb.agc_urls import source_snapshot_id
from legal_kb.domain_map import apply_domain_map_corrections
from legal_kb.full_reconcile import (
    build_full_reconciliation_report,
    reconcile_all,
)
from legal_kb.reconcile import load_jsonl

BASE = ROOT / "datasets"
SEED = BASE / "lom_principal_acts_seed.jsonl"
DOMAIN = BASE / "lom_domain_seed_map.json"
OUT_DIR = BASE / "verified" / "lom"
REPORTS = BASE / "reports"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    seed_rows = load_jsonl(SEED)
    domain_map = json.loads(DOMAIN.read_text(encoding="utf-8"))
    generated_at = "2026-03-23"
    snapshot_id = source_snapshot_id(generated_at)
    verified_at = None  # no live verification performed in this run

    records = reconcile_all(seed_rows, snapshot_id=snapshot_id, verified_at=verified_at)

    # Apply domain classifications from domain map to records
    corrected_map = apply_domain_map_corrections(domain_map)
    domain_lookup: dict[int, list[str]] = {}
    for dom in corrected_map.get("domains", []):
        for a in dom.get("actSeeds", []):
            domain_lookup.setdefault(a["actNo"], []).append(dom["id"])
    # Federal constitution
    domain_lookup[None] = ["federal_constitution"]
    for r in records:
        if not r.get("domains"):
            r["domains"] = domain_lookup.get(r.get("actNo"), [])

    # Write verified catalog
    (OUT_DIR / "lom_verified_catalog.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Write corrected domain map to verified
    (OUT_DIR / "lom_verified_domain_map.json").write_text(
        json.dumps(corrected_map, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Write reconciliation report
    report = build_full_reconciliation_report(records, domain_map)
    (REPORTS / "lom_full_reconciliation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Write unverified records list
    unverified = [r for r in records if r["verification"]["sourceVerification"] != "verified"
                  or r["verification"]["statusVerification"] != "verified"
                  or r["verification"]["contentVerification"] != "verified"]
    (REPORTS / "lom_unverified_records.json").write_text(
        json.dumps([{"id": r["id"], "actNo": r["actNo"], "titleEn": r["titleEn"],
                     "sourceVerification": r["verification"]["sourceVerification"],
                     "statusVerification": r["verification"]["statusVerification"],
                     "contentVerification": r["verification"]["contentVerification"],
                     "effectiveStatus": r["sourceTimeline"]["effectiveStatus"]} for r in unverified],
                   ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Summary
    print(f"total_records={len(records)}")
    print(f"acts={len([r for r in records if r['actNo'] is not None])}")
    print(f"constitution={len([r for r in records if r['actNo'] is None])}")
    print(f"source_verified={report['counts']['sourceVerified']}")
    print(f"status_verified={report['counts']['statusVerified']}")
    print(f"content_verified={report['counts']['contentVerified']}")
    print(f"unknown_commencement={report['counts']['unknownCommencement']}")
    print(f"repealed={report['counts']['repealed']}")
    print(f"not_yet_in_force={report['counts']['notYetInForce']}")
    print(f"domain_count={report['domainMapping']['domainCount']}")
    print(f"total_act_seeds={report['domainMapping']['totalActSeeds']}")
    print(f"report={REPORTS / 'lom_full_reconciliation_report.json'}")
    print(f"catalog={OUT_DIR / 'lom_verified_catalog.json'}")


if __name__ == "__main__":
    main()
