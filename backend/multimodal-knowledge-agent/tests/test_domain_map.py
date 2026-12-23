import json
from pathlib import Path

from legal_kb.domain_map import apply_domain_map_corrections
from legal_kb.reconcile import audit_domain_map


BASE = Path(__file__).resolve().parents[1] / "datasets"


def test_corrected_domain_map_resolves_known_errors():
    domain = json.loads((BASE / "lom_domain_seed_map.json").read_text())
    corrected = apply_domain_map_corrections(domain)
    issues = audit_domain_map(corrected)
    types = {(i['type'], i.get('actNo')) for i in issues}
    # original known bad why's should be gone
    assert ('wrong_why', 55) not in types
    assert ('wrong_why', 372) not in types
    # 889 still needs provenance check by rule (we keep flagging until full verification workflow), but text now mentions not yet in force
    # find 889 entry
    ip = [d for d in corrected['domains'] if d['id'] == 'ip_technology'][0]
    acts = {a['actNo']: a for a in ip['actSeeds']}
    assert 291 in acts
    assert 'Patents Act 1983' in acts[291]['why']
    assert 'Banking and Financial Institutions Act 1989' in acts[372]['why']
    assert 'not yet in force' in [d for d in corrected['domains'] if d['id']=='pdpa_privacy_cyber'][0]['actSeeds'][-1]['why'].lower()
