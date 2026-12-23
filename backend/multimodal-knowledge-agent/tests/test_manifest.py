import json
from pathlib import Path


BASE = Path(__file__).resolve().parents[1] / "datasets"


def test_manifest_counts_and_policy():
    m = json.loads((BASE / "normalized/lom/lom_verification_manifest.json").read_text())
    assert m['totalRecords'] == 889
    assert m['counts']['sourceVerified'] == 6  # 55,291,372,93,125,889
    assert m['counts']['statusVerified'] == 2  # 93,889 (125/55/291/372 remain status_unverified pending full verification)
    assert m['counts']['contentVerified'] == 0
    assert 'noCurrentLawCitationUnless' in m['policy']

    by = {r['actNo']: r for r in m['records']}
    assert by[889]['effectiveStatus'] == 'not_yet'
    assert by[889]['sourceVerification'] == 'verified'
    assert by[889]['statusVerification'] == 'verified'
    assert by[93]['effectiveStatus'] == 'repealed'
    assert by[93]['statusVerification'] == 'verified'
    assert by[125]['effectiveStatus'] == 'repealed'
    assert by[125]['statusVerification'] == 'status_unverified'  # successor/repeal linkage needs explicit verification
    assert by[55]['effectiveStatus'] == 'status_unverified'
