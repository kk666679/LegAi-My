from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from typing import Any

import yaml


@dataclass
class KBSection:
    section_no: int
    section_id: str
    title: str
    body: str
    source: str | None = None
    themes: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    as_of: str = "2026-03"
    verification_status: str = "draft_unverified"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


THEME_BY_SECTION = {
    1: ["Contract & Illegality", "Company Law"],
    2: ["Contract & Illegality", "Property & Succession", "Debentures"],
    3: ["Limitation & Remedies", "Unjust Enrichment"],
    4: ["International & Public Law", "Human Rights"],
    5: ["Property & Succession", "Estate Administration"],
    6: ["Technology Law", "Cybersecurity", "Human-in-the-Loop"],
    7: ["Technology Law", "Legal Profession", "Human-in-the-Loop", "AI"],
    8: ["Contract & Illegality", "Arbitration"],
    9: ["Technology Law", "Digital Assets"],
    10: ["ESG & Sustainability", "Human-in-the-Loop"],
    11: ["Technology Law", "Data Protection", "PDPA"],
    12: ["Technology Law", "Judiciary", "Human-in-the-Loop", "AI"],
    13: ["Human-in-the-Loop", "AI", "Governance"],
    14: ["ASEAN", "Comparative Law", "Regional Integration"],
}


def slugify(text: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return value[:80] or "section"


def parse_frontmatter(md: str) -> tuple[dict[str, Any], str]:
    """Parse YAML frontmatter from markdown. Returns (metadata, body_without_frontmatter)."""
    if not md.startswith("---"):
        return {}, md
    parts = md.split("---", 2)
    if len(parts) < 3:
        return {}, md
    try:
        meta = yaml.safe_load(parts[1]) or {}
    except Exception:
        meta = {}
    body = parts[2].lstrip("\n")
    return meta, body


def extract_section_tags(body: str) -> list[str]:
    """Extract tags from `[TAGS: ...]` markers in section body."""
    match = re.search(r"`\[TAGS:\s*(.+?)\]`", body)
    if not match:
        return []
    return [t.strip() for t in match.group(1).split(",") if t.strip()]


def parse_kb_markdown(md: str, *, kb_id: str = "my-legal-dev-2022-2026") -> list[KBSection]:
    """Parse markdown into KB sections.

    Captures `## Section N: ...` headings and selected non-numbered headings
    (Timeline/Matrix/ASEAN) as synthetic sections with section_no >= 100.
    Also parses YAML frontmatter for document-level metadata.
    """
    frontmatter, body = parse_frontmatter(md)

    pattern = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(body))
    sections: list[KBSection] = []
    synthetic_no = 100
    for i, m in enumerate(matches):
        heading = m.group(1).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        sec_body = body[start:end].strip()

        sec_match = re.match(r"Section\s+(\d+):\s*(.+)", heading)
        if sec_match:
            section_no = int(sec_match.group(1))
            title = sec_match.group(2).strip()
            themes = THEME_BY_SECTION.get(section_no, [])
        else:
            lower = heading.lower()
            if "timeline" in lower:
                section_no = synthetic_no
                synthetic_no += 1
                title = heading
                themes = ["Timeline"]
            elif "cross-reference matrix" in lower or "matrix" in lower:
                section_no = synthetic_no
                synthetic_no += 1
                title = heading
                themes = ["Matrix"]
            elif "asean" in lower:
                section_no = synthetic_no
                synthetic_no += 1
                title = heading
                themes = ["ASEAN", "Comparative Law"]
            else:
                continue

        source_match = re.search(r"\*\*Source:\*\*\s*(.+)", sec_body)
        tags = extract_section_tags(sec_body)
        section_id = f"{kb_id}:s{section_no}:{slugify(title)}"
        sections.append(
            KBSection(
                section_no=section_no,
                section_id=section_id,
                title=title,
                body=sec_body,
                source=source_match.group(1).strip() if source_match else None,
                themes=themes,
                tags=tags,
                as_of=frontmatter.get("updated", "2026-03"),
                verification_status="draft_unverified",
            )
        )
    return sections


def kb_source_id(kb_id: str, section_no: int) -> str:
    return f"kb:{kb_id}:section:{section_no}"


def kb_document_meta(kb_id: str, section: KBSection, frontmatter: dict[str, Any] | None = None) -> dict[str, Any]:
    fm = frontmatter or {}
    return {
        "kb_id": kb_id,
        "section_id": section.section_id,
        "section_no": section.section_no,
        "title": section.title,
        "themes": section.themes,
        "tags": section.tags,
        "as_of": section.as_of,
        "source": section.source,
        "verification_status": section.verification_status,
        "draft_only": True,
        "content_sha256": hashlib.sha256(section.body.encode("utf-8")).hexdigest(),
        "doc_number": fm.get("doc_number", "KB-MY-2026-v2"),
        "version": fm.get("version", "2.0"),
        "jurisdiction": fm.get("jurisdiction", "MY"),
        "doc_type": fm.get("doc_type", "Research"),
    }


def _normalize_doc_type(value: str | None) -> str:
    raw = (value or "kb_section").strip().lower()
    allowed = {"statute", "judgment", "contract", "memo", "regulation", "filing", "kb_section", "other"}
    if raw in allowed:
        return raw
    mapping = {"research": "kb_section", "kb": "kb_section", "knowledge_base": "kb_section"}
    return mapping.get(raw, "kb_section")


def _normalize_legal_system(value: str | None) -> str:
    raw = (value or "mixed").strip().lower().replace("-", "_").replace(" ", "_")
    allowed = {"common_law", "civil_law", "mixed", "religious", "customary", "other"}
    return raw if raw in allowed else "mixed"


def section_to_legal_document(kb_id: str, section: KBSection, frontmatter: dict[str, Any] | None = None) -> dict[str, Any]:
    fm = frontmatter or {}
    return {
        "doc_type": _normalize_doc_type(fm.get("doc_type")),
        "jurisdiction": str(fm.get("jurisdiction", "MY") or "MY"),
        "legal_system": _normalize_legal_system(fm.get("legal_system")),
        "language": "en",
        "in_force": True,
        "privilege": "public",
        "source_id": kb_source_id(kb_id, section.section_no),
        "citation": f"KB {kb_id} §{section.section_no}",
        "title": f"Section {section.section_no}: {section.title}",
        "body": section.body,
        "meta": kb_document_meta(kb_id, section, frontmatter),
    }



def parse_kb_with_frontmatter(md: str, *, kb_id: str = "my-legal-dev-2022-2026") -> tuple[dict[str, Any], list[KBSection]]:
    """Parse full KB markdown including frontmatter. Returns (frontmatter, sections)."""
    fm, body = parse_frontmatter(md)
    sections = parse_kb_markdown(md, kb_id=kb_id)
    return fm, sections
