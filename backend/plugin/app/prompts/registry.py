"""Prompt registry: loads prompt templates and renders agent system prompts."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.core.logging import get_logger
from app.prompts.base import BASE_SYSTEM_PROMPT, DEFAULT_AGENT_PROMPT, PLATFORM_NAME, PROMPT_VERSION

log = get_logger(__name__)

_VAR_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_.-]+)\s*\}\}")


@dataclass(frozen=True)
class PromptTemplate:
    agent_type: str
    text: str
    source: str
    version: str = PROMPT_VERSION


@dataclass(frozen=True)
class PromptRenderResult:
    agent_type: str
    prompt: str
    source: str
    version: str
    variables: dict[str, Any] = field(default_factory=dict)
    missing_variables: tuple[str, ...] = ()


class PromptRegistry:
    """Loads prompt templates from app/prompts/templates and composes system prompts."""

    def __init__(self, templates_dir: str | Path = "app/prompts/templates"):
        self.templates_dir = Path(templates_dir)
        self._cache: dict[str, PromptTemplate] = {}

    @staticmethod
    def _safe_agent_type(agent_type: str) -> str:
        safe = agent_type.strip().replace("/", "_").replace("\\", "_")
        if not safe or not re.fullmatch(r"[A-Za-z0-9_.-]+", safe):
            raise ValueError(f"Invalid agent_type for prompt template: {agent_type!r}")
        return safe

    def _template_path(self, agent_type: str) -> Path:
        return self.templates_dir / f"{self._safe_agent_type(agent_type)}.md"

    def has(self, agent_type: str) -> bool:
        return self._template_path(agent_type).exists()

    def list_templates(self) -> list[str]:
        if not self.templates_dir.exists():
            return []
        return sorted(p.stem for p in self.templates_dir.glob("*.md"))

    def load(self, agent_type: str) -> PromptTemplate:
        safe = self._safe_agent_type(agent_type)
        if safe in self._cache:
            return self._cache[safe]
        path = self._template_path(safe)
        if path.exists():
            text = path.read_text(encoding="utf-8").strip()
            tpl = PromptTemplate(agent_type=safe, text=text, source=str(path))
        else:
            tpl = PromptTemplate(agent_type=safe, text=DEFAULT_AGENT_PROMPT, source="default")
        self._cache[safe] = tpl
        return tpl

    def render(self, template: str, *, strict: bool = False, **variables: Any) -> PromptRenderResult:
        rendered = template
        missing: list[str] = []
        for key in _VAR_RE.findall(template):
            if key in variables:
                rendered = rendered.replace("{{" + key + "}}", str(variables[key]))
                rendered = rendered.replace("{{ " + key + " }}", str(variables[key]))
            else:
                missing.append(key)
        if strict and missing:
            raise KeyError(f"Missing prompt variables: {', '.join(sorted(set(missing)))}")
        return PromptRenderResult(
            agent_type=str(variables.get("agent_type", "")),
            prompt=rendered,
            source=str(variables.get("_source", "")),
            version=PROMPT_VERSION,
            variables=dict(variables),
            missing_variables=tuple(sorted(set(missing))),
        )

    def get_system_prompt(
        self,
        agent_type: str,
        *,
        specialization: str = "",
        include_guardrails: bool = True,
        **variables: Any,
    ) -> str:
        tpl = self.load(agent_type)
        vars_map = {
            "agent_type": tpl.agent_type,
            "platform": PLATFORM_NAME,
            "prompt_version": PROMPT_VERSION,
            "specialization": specialization,
            **variables,
        }
        agent_render = self.render(tpl.text, **vars_map)
        parts: list[str] = []
        if include_guardrails:
            parts.append(self.render(BASE_SYSTEM_PROMPT, **vars_map).prompt.strip())
        parts.append(agent_render.prompt.strip())
        if specialization:
            parts.append("## Runtime specialization\n" + specialization.strip())
        prompt = "\n\n".join(p for p in parts if p).strip()
        if agent_render.missing_variables:
            log.debug(
                "prompt_missing_variables",
                agent_type=tpl.agent_type,
                missing=list(agent_render.missing_variables),
            )
        return prompt

    def describe(self, agent_type: str) -> dict[str, Any]:
        tpl = self.load(agent_type)
        return {
            "agent_type": tpl.agent_type,
            "source": tpl.source,
            "version": tpl.version,
            "has_template": tpl.source != "default",
            "path": str(self._template_path(tpl.agent_type)),
        }

    def clear_cache(self) -> None:
        self._cache.clear()


prompt_registry = PromptRegistry()


def get_system_prompt(agent_type: str, *, specialization: str = "", **variables: Any) -> str:
    return prompt_registry.get_system_prompt(agent_type, specialization=specialization, **variables)
