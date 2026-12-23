from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from legal_kb.domain_map import apply_domain_map_corrections  # noqa: E402
from legal_kb.reconcile import (  # noqa: E402
    build_report,
    build_verification_manifest,
    load_jsonl,
    normalize_seed_record,
)

BASE = ROOT / "datasets"
SEED = BASE / "lom_principal_acts_seed.jsonl"
DOMAIN = BASE / "lom_domain_seed_map.json"
OUT_DIR = BASE / "normalized" / "lom"
REPORTS = BASE / "reports"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    seed_rows = load_jsonl(SEED)
    domain_map = json.loads(DOMAIN.read_text(encoding="utf-8"))
    snapshot_id = "lom-original-2026-03-23"

    normalized = [normalize_seed_record(r, snapshot_id=snapshot_id) for r in seed_rows]
    (OUT_DIR / "lom_normalized_catalog.json").write_text(
        json.dumps(normalized, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    corrected_map = apply_domain_map_corrections(domain_map)
    (OUT_DIR / "lom_normalized_domain_map.json").write_text(
        json.dumps(corrected_map, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    manifest = build_verification_manifest(normalized, snapshot_id=snapshot_id)
    (OUT_DIR / "lom_verification_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    report = build_report(seed_rows, domain_map)
    report["correctedDomainMapPath"] = str((OUT_DIR / "lom_normalized_domain_map.json").relative_to(ROOT))
    report["normalizedCatalogPath"] = str((OUT_DIR / "lom_normalized_catalog.json").relative_to(ROOT))
    report["verificationManifestPath"] = str((OUT_DIR / "lom_verification_manifest.json").relative_to(ROOT))
    (REPORTS / "lom_reconciliation_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (REPORTS / "lom_domain_mapping_errors.json").write_text(
        json.dumps(report["mappingIssues"], ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"normalized={len(normalized)}")
    print(f"mapping_issues={report['mappingIssueCount']}")
    print(f"corrected_domain_map={OUT_DIR / 'lom_normalized_domain_map.json'}")
    print(f"manifest={OUT_DIR / 'lom_verification_manifest.json'}")
    print(f"report={REPORTS / 'lom_reconciliation_report.json'}")


if __name__ == "__main__":
    main()
