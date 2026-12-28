from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class Skill:
    skill_id: str
    name: str
    agents_id: str | None = None
    description: str | None = None
    role: str | None = None
    worker: str | None = None
    queue: str | None = None
    tools: list[str] = field(default_factory=list)
    skill: str | None = None
    when_to_use: str | None = None
    trigger_keywords: list[str] = field(default_factory=list)
    system_prompt: str | None = None
    rules: list[str] = field(default_factory=list)
    knowledge_as_of: str | None = None
    version: str | None = None
    author: str | None = None
    platform: str | None = None
    body: str = ""
    file_path: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "agents_id": self.agents_id,
            "description": self.description,
            "role": self.role,
            "worker": self.worker,
            "queue": self.queue,
            "tools": self.tools,
            "skill": self.skill,
            "when_to_use": self.when_to_use,
            "trigger_keywords": self.trigger_keywords,
            "system_prompt": self.system_prompt,
            "rules": self.rules,
            "knowledge_as_of": self.knowledge_as_of,
            "version": self.version,
            "author": self.author,
            "platform": self.platform,
            "body": self.body,
            "file_path": self.file_path,
        }


def parse_skill_file(file_path: Path) -> Skill | None:
    """Parse a .SKILL.md file with YAML frontmatter."""
    content = file_path.read_text(encoding="utf-8")
    if not content.startswith("---"):
        return None

    parts = content.split("---", 2)
    if len(parts) < 3:
        return None

    try:
        frontmatter = yaml.safe_load(parts[1]) or {}
    except Exception:
        frontmatter = {}

    body = parts[2].lstrip("\n")

    skill = Skill(
        skill_id=frontmatter.get("skill_id", file_path.stem.replace(".SKILL", "")),
        name=frontmatter.get("name", frontmatter.get("skill_id", file_path.stem)),
        agents_id=frontmatter.get("agents_id"),
        description=frontmatter.get("description"),
        role=frontmatter.get("role"),
        worker=frontmatter.get("worker"),
        queue=frontmatter.get("queue"),
        tools=frontmatter.get("tools", []) or [],
        skill=frontmatter.get("skill"),
        when_to_use=frontmatter.get("when_to_use"),
        trigger_keywords=frontmatter.get("trigger_keywords", []) or [],
        system_prompt=frontmatter.get("system_prompt"),
        rules=frontmatter.get("rules", []) or [],
        knowledge_as_of=frontmatter.get("knowledge_as_of"),
        version=frontmatter.get("version"),
        author=frontmatter.get("author"),
        platform=frontmatter.get("platform"),
        body=body,
        file_path=str(file_path),
    )
    return skill


class SkillRegistry:
    """Registry for loading and managing legal skills from .SKILL.md files."""

    def __init__(self, skills_root: str | Path | None = None):
        self.skills_root = (
            Path(skills_root)
            if skills_root is not None
            else Path(__file__).resolve().parent / "skills"
        )
        self._skills: dict[str, Skill] = {}
        self._by_category: dict[str, list[Skill]] = {
            "master": [],
            "core_pipeline": [],
            "domains": [],
            "integrations": [],
            "dev": [],
        }

    def load_all(self) -> dict[str, Skill]:
        """Load all skills from the skills directory."""
        self._skills.clear()
        for category in self._by_category:
            self._by_category[category].clear()

        # Load master skills
        master_dir = self.skills_root / "00_master"
        if master_dir.exists():
            for f in master_dir.glob("*.SKILL.md"):
                skill = parse_skill_file(f)
                if skill:
                    self._skills[skill.skill_id] = skill
                    self._by_category["master"].append(skill)

        # Load core pipeline skills
        core_dir = self.skills_root / "01_core_pipeline"
        if core_dir.exists():
            for f in core_dir.glob("*.SKILL.md"):
                skill = parse_skill_file(f)
                if skill:
                    self._skills[skill.skill_id] = skill
                    self._by_category["core_pipeline"].append(skill)

        # Load domain skills
        domains_dir = self.skills_root / "02_domains"
        if domains_dir.exists():
            for f in domains_dir.glob("*.SKILL.md"):
                skill = parse_skill_file(f)
                if skill:
                    self._skills[skill.skill_id] = skill
                    self._by_category["domains"].append(skill)

        # Load integration skills
        integrations_dir = self.skills_root / "03_integrations"
        if integrations_dir.exists():
            for f in integrations_dir.glob("*.SKILL.md"):
                skill = parse_skill_file(f)
                if skill:
                    self._skills[skill.skill_id] = skill
                    self._by_category["integrations"].append(skill)

        # Load dev workflow skills
        dev_dir = self.skills_root / "04_dev"
        if dev_dir.exists():
            for f in dev_dir.glob("*.SKILL.md"):
                skill = parse_skill_file(f)
                if skill:
                    self._skills[skill.skill_id] = skill
                    self._by_category["dev"].append(skill)

        return self._skills

    def get_skill(self, skill_id: str) -> Skill | None:
        return self._skills.get(skill_id)

    def get_skills_by_category(self, category: str) -> list[Skill]:
        return self._by_category.get(category, [])

    def find_skills_by_keyword(self, keyword: str) -> list[Skill]:
        """Find skills matching a keyword in trigger_keywords or name."""
        keyword_lower = keyword.lower()
        results = []
        for skill in self._skills.values():
            if keyword_lower in skill.name.lower():
                results.append(skill)
                continue
            for kw in skill.trigger_keywords:
                if keyword_lower in kw.lower():
                    results.append(skill)
                    break
        return results

    def get_domain_skill_for_area(self, legal_area: str) -> Skill | None:
        """Route to appropriate domain skill based on legal area."""
        area_lower = legal_area.lower()
        routing_map = {
            "company": "malaysian-company-law-expert",
            "corporate": "malaysian-company-law-expert",
            "contract": "malaysian-contract-law-expert",
            "litigation": "malaysian-civil-litigation-expert",
            "civil": "malaysian-civil-litigation-expert",
            "property": "malaysian-conveyancing-expert",
            "conveyancing": "malaysian-conveyancing-expert",
            "criminal": "malaysian-criminal-procedure-expert",
            "cyber": "malaysian-cyber-law-expert",
            "pdpa": "legal-privacy-domain",
            "privacy": "legal-privacy-domain",
            "data protection": "legal-privacy-domain",
            "crypto": "malaysian-digital-assets-expert",
            "digital asset": "malaysian-digital-assets-expert",
            "nft": "malaysian-digital-assets-expert",
            "employment": "malaysian-employment-expert",
            "hr": "malaysian-employment-expert",
            "environment": "malaysian-environmental-law-expert",
            "esg": "malaysian-esg-expert",
            "sustainability": "malaysian-esg-expert",
            "tort": "legal-tort-law",
            "negligence": "legal-tort-law",
            "defamation": "legal-tort-law",
            "family": "malaysian-family-law-expert",
            "divorce": "malaysian-family-law-expert",
            "evidence": "malaysian-evidence-law-expert",
            "ethics": "malaysian-legal-ethics-expert",
            "banking": "malaysian-banking-finance-expert",
            "finance": "malaysian-banking-finance-expert",
            "human rights": "malaysian-human-rights-expert",
            "ip": "malaysian-intellectual-property-expert",
            "intellectual property": "malaysian-intellectual-property-expert",
            "copyright": "malaysian-intellectual-property-expert",
            "trademark": "malaysian-intellectual-property-expert",
            "patent": "malaysian-intellectual-property-expert",
            "adr": "malaysian-adr-expert",
            "mediation": "malaysian-adr-expert",
            "arbitration": "malaysian-arbitration-nonparty-expert",
            "probate": "malaysian-probate-estate-expert",
            "estate": "malaysian-probate-estate-expert",
        }

        for key, skill_id in routing_map.items():
            if key in area_lower:
                skill = self.get_skill(skill_id)
                if skill is not None:
                    return skill
                # Resolve legacy aliases through domain registry if present.
                try:
                    from app.agents.domain_registry import resolve_domain_skill_id

                    resolved = resolve_domain_skill_id(skill_id)
                    if resolved != skill_id:
                        skill = self.get_skill(resolved)
                        if skill is not None:
                            return skill
                except Exception:
                    pass
        return None


# Global registry instance
skill_registry = SkillRegistry()


def load_skills() -> dict[str, Skill]:
    """Load all skills into the global registry."""
    return skill_registry.load_all()