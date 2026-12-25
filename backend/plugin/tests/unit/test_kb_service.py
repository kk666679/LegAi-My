from __future__ import annotations

from app.services.kb import parse_kb_markdown, section_to_legal_document

SAMPLE = """# KB

## Section 1: Test A

**Source:** Test Source

Body A

## Section 2: Test B

Body B

## 2025-2026 Legislative Timeline

| Date | Legislation | Status |
|------|-------------|--------|
| Jan 2025 | X | Enforced |
"""


def test_parse_kb_markdown_sections():
    sections = parse_kb_markdown(SAMPLE, kb_id="kb1")
    assert len(sections) == 3
    assert sections[0].section_no == 1
    assert sections[0].title == "Test A"
    assert sections[0].source == "Test Source"
    assert sections[0].verification_status == "draft_unverified"
    assert sections[2].section_no >= 100
    assert "Timeline" in sections[2].themes


def test_section_to_legal_document_shape():
    section = parse_kb_markdown(SAMPLE, kb_id="kb1")[0]
    doc = section_to_legal_document("kb1", section)
    assert doc["doc_type"] == "kb_section"
    assert doc["jurisdiction"] == "MY"
    assert doc["privilege"] == "public"
    assert doc["meta"]["kb_id"] == "kb1"
    assert doc["meta"]["verification_status"] == "draft_unverified"
    assert doc["meta"]["draft_only"] is True
