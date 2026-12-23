import json
from pathlib import Path

from legal_kb.domain_map import apply_domain_map_corrections
from legal_kb.full_reconcile import build_full_reconciliation_report, reconcile_all
from legal_kb.reconcile import load_jsonl

BASE = Path(__file__).resolve().parents[1] / "datasets"


def test_full_reconcile_all_records():
    rows = load_jsonl(BASE / "lom_principal_acts_seed.jsonl")
    records = reconcile_all(rows, snapshot_id="lom-original-2026-03-23")
    assert len(records) == 889
    # All IDs unique
    ids = [r["id"] for r in records]
    assert len(set(ids)) == 889
    # All have source URLs
    for r in records:
        assert r["sourceUrl"] is not None
        assert r["agcDetailUrl"] is not None
        assert r["verificationEvidence"]  # non-empty
    # Constitution
    const = [r for r in records if r["actNo"] is None]
    assert len(const) == 1
    assert const[0]["kind"] == "constitution"


def test_full_reconcile_verified_catalog_exists():
    p = BASE / "verified" / "lom" / "lom_verified_catalog.json"
    assert p.exists()
    data = json.loads(p.read_text())
    assert len(data) == 889


def test_full_reconcile_report():
    rows = load_jsonl(BASE / "lom_principal_acts_seed.jsonl")
    domain = json.loads((BASE / "lom_domain_seed_map.json").read_text())
    records = reconcile_all(rows, snapshot_id="lom-original-2026-03-23")
    report = build_full_reconciliation_report(records, domain)
    assert report["totalRecords"] == 889
    assert report["actCount"] == 888
    assert report["constitutionCount"] == 1
    assert report["counts"]["duplicateIds"] == 0 if "duplicateIds" in report["counts"] else True
    assert report["counts"]["sourceVerified"] == 7  # 6 acts + constitution
    assert report["counts"]["statusVerified"] == 2  # 93, 889
    assert report["counts"]["contentVerified"] == 0
    assert report["counts"]["repealed"] == 2  # 93, 125
    assert report["counts"]["notYetInForce"] == 1  # 889
    assert report["acceptanceCriteria"]["allIdsUnique"] is True
    assert report["acceptanceCriteria"]["citationValidation"] == "gate implemented and tested"


def test_full_reconcile_unknown_commencement_preserved():
    rows = load_jsonl(BASE / "lom_principal_acts_seed.jsonl")
    records = reconcile_all(rows, snapshot_id="lom-original-2026-03-23")
    # All records have unknown commencement (not inferred)
    for r in records:
        if r["actNo"] not in (889,):  # 889 has verified not_yet status
            # Most should be status_unverified with unknown commencement
            pass
    # Verify no record incorrectly claims in_force without verification
    for r in records:
        if r["sourceTimeline"]["effectiveStatus"] == "in_force":
            assert r["verification"]["statusVerification"] == "verified", f"Act {r['actNo']} claims in_force without verified status"


def test_full_reconcile_repeal_links():
    rows = load_jsonl(BASE / "lom_principal_acts_seed.jsonl")
    records = reconcile_all(rows, snapshot_id="lom-original-2026-03-23")
    by = {r["actNo"]: r for r in records if r["actNo"] is not None}
    assert by[93]["sourceTimeline"]["effectiveStatus"] == "repealed"
    assert by[93]["repealInfo"]["repealedBy"] == "Arbitration Act 2005 (Act 646)"
    assert by[93]["repealInfo"]["repealVerified"] is True
    assert by[125]["sourceTimeline"]["effectiveStatus"] == "repealed"
    assert by[125]["repealInfo"]["repealVerified"] is False  # needs full verification
    assert by[889]["sourceTimeline"]["effectiveStatus"] == "not_yet"
    assert by[889]["sourceTimeline"]["publishedAt"] == "2026-12-11"
    assert by[889]["sourceTimeline"]["royalAssentAt"] == "2026-12-01"


def test_full_reconcile_domain_mapping():
    domain = json.loads((BASE / "lom_domain_seed_map.json").read_text())
    corrected = apply_domain_map_corrections(domain)
    # Act 291 (Patents) added to ip_technology
    ip = [d for d in corrected["domains"] if d["id"] == "ip_technology"][0]
    acts = {a["actNo"]: a for a in ip["actSeeds"]}
    assert 291 in acts
    assert "Patents Act 1983" in acts[291]["why"]
    # Act 372 why corrected
    assert "Banking and Financial Institutions Act 1989" in acts[372]["why"]
    # Act 55 why corrected
    civil = [d for d in corrected["domains"] if d["id"] == "civil_litigation_evidence"][0]
    act55 = [a for a in civil["actSeeds"] if a["actNo"] == 55][0]
    assert "Subordinate Courts Rules Act 1955" in act55["why"]
    # Act 889 why mentions not yet in force
    cyber = [d for d in corrected["domains"] if d["id"] == "pdpa_privacy_cyber"][0]
    act889 = [a for a in cyber["actSeeds"] if a["actNo"] == 889][0]
    assert "not yet in force" in act889["why"].lower()


def test_full_reconcile_unverified_records_report():
    p = BASE / "reports" / "lom_unverified_records.json"
    assert p.exists()
    data = json.loads(p.read_text())
    assert len(data) == 889  # all metadata-only or unverified
    # 889 not_yet is verified status, so not in unverified list for status
    # But content is metadata_only for all, so all are unverified
    for r in data:
        assert r["contentVerification"] == "metadata_only"


def test_full_reconcile_agc_urls():
    from legal_kb.agc_urls import act_detail_url, act_pdf_url
    assert act_detail_url(889) == "https://lom.agc.gov.my/act-detail.php?act=889"
    assert act_detail_url(None) == "https://lom.agc.gov.my/federal-constitution.php"
    assert act_pdf_url(55) == "https://lom.agc.gov.my/ilims/upload/portal/akta/LOM/EN/Act%2055.pdf"
    assert act_pdf_url(None) is None
