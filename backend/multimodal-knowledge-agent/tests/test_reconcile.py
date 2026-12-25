import json
from pathlib import Path

from legal_kb.reconcile import (
    audit_domain_map,
    build_report,
    load_jsonl,
    normalize_seed_record,
)

BASE = Path(__file__).resolve().parents[1] / "datasets"


def test_seed_loads_and_has_expected_size():
    rows = load_jsonl(BASE / "lom_principal_acts_seed.jsonl")
    assert len(rows) == 889
    assert len({r['id'] for r in rows}) == 889


def test_domain_map_flags_known_issues():
    domain = json.loads((BASE / "lom_domain_seed_map.json").read_text())
    issues = audit_domain_map(domain)
    types = {(i['type'], i.get('actNo')) for i in issues}
    assert ('wrong_why', 55) in types
    assert ('wrong_why', 372) in types
    assert ('provenance_check', 889) in types
    assert ('legacy_status_check', 93) in types
    assert ('legacy_status_check', 125) in types


def test_normalize_applies_known_fixes():
    rows = load_jsonl(BASE / "lom_principal_acts_seed.jsonl")
    by = {r['actNo']: r for r in rows}
    n889 = normalize_seed_record(by[889], snapshot_id='lom-original-2026-03-23')
    assert n889['sourceTimeline']['effectiveStatus'] == 'not_yet'
    assert n889['sourceTimeline']['publishedAt'] == '2026-12-11'
    assert n889['sourceTimeline']['royalAssentAt'] == '2026-12-01'
    assert n889['verification']['statusVerification'] == 'verified'
    assert n889['systemTimeline']['sourceSnapshotId'] == 'lom-original-2026-03-23'

    n93 = normalize_seed_record(by[93], snapshot_id='lom-original-2026-03-23')
    assert n93['sourceTimeline']['effectiveStatus'] == 'repealed'

    n55 = normalize_seed_record(by[55], snapshot_id='lom-original-2026-03-23')
    assert n55['verification']['sourceVerification'] == 'verified'
    assert n55['sourceTimeline']['effectiveStatus'] == 'status_unverified'


def test_build_report_counts():
    rows = load_jsonl(BASE / "lom_principal_acts_seed.jsonl")
    domain = json.loads((BASE / "lom_domain_seed_map.json").read_text())
    report = build_report(rows, domain)
    assert report['totalRecords'] == 889
    assert report['duplicateIds'] == []
    assert report['duplicateActNos'] == []
    assert report['mappingIssueCount'] > 0
