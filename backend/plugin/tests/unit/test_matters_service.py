from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
import uuid

from app.services.matters import _serialize_matter, _normalize_status, _priority, _matter_number


def test_normalize_status_aliases():
    assert _normalize_status('intake') == 'open'
    assert _normalize_status('in_progress') == 'active'
    assert _normalize_status('on-hold') == 'on_hold'
    assert _normalize_status('closed') == 'closed'


def test_priority_defaults():
    assert _priority(None) == 'medium'
    assert _priority('HIGH') == 'high'
    assert _priority('weird') == 'medium'


def test_serialize_matter_includes_ui_aliases():
    now = datetime.now(timezone.utc)
    matter = SimpleNamespace(
        id=uuid.uuid4(),
        client_id=None,
        title='Matter A',
        description='Desc',
        jurisdiction='MY',
        legal_system='common_law',
        language='en',
        status='intake',
        matter_number=None,
        matter_type='LITIGATION',
        priority='high',
        court='High Court',
        case_number='WA-22NCC-1/2026',
        assigned_to='user-1',
        deadline_at=now,
        opened_at=now,
        last_activity_at=now,
        created_at=now,
        updated_at=now,
        meta={'source': 'test'},
    )
    out = _serialize_matter(matter)
    assert out['matterNumber'].startswith('M-')
    assert out['matterType'] == 'LITIGATION'
    assert out['caseNumber'] == 'WA-22NCC-1/2026'
    assert out['status'] == 'open'
    assert out['priority'] == 'high'
