from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.agents.runner import AgentRunner
from app.agents.skill_loader import Skill, skill_registry
from app.agents.tools import register_all_tools
from app.core.config import get_settings
from app.core.db import get_sessionmaker
from app.llm.tgi import LLMRouter, TGIClient
from app.mcp.registry import MCPToolRegistry
from app.mcp.server import registry as shared_registry


class DomainSkillAgent(LegalAgent):
    """Generic domain agent that executes a 02_domains skill via the shared AgentRunner."""

    agent_type = "domain-skill"
    skill_id: str | None = None
    default_model_role = "large"
    max_steps = 20
    escalate_at_severity = Severity.medium

    def _resolve_skill(self) -> Skill | None:
        skill_registry.load_all()
        skill_id = self.skill_id or self.agent_type
        skill = skill_registry.get_skill(skill_id)
        if skill is not None:
            return skill
        for s in skill_registry._skills.values():
            if s.skill_id == self.agent_type or s.agents_id == self.agent_type:
                return s
        return None

    def _allowed_actions_for_skill(self, skill: Skill | None) -> set[str]:
        actions: set[str] = {
            "pg_hybrid_search",
            "kb_search",
            "search_statutes",
            "lookup_citation",
            "fetch_source_paragraph",
            "compare_holding_to_claim",
            "report_finding",
        }
        if skill and skill.tools:
            known = {
                "legal_retrieve",
                "legal_analyse",
                "legal_draft",
                "legal_validate",
                "legal_debate",
                "legal_privacy",
                "legal_audit",
                "legal_orchestrate",
                "legal_monitor",
                "legal_index",
                "legal_test",
            }
            for t in skill.tools:
                if t in known:
                    continue
                actions.add(t)
        return actions

    def _system_prompt(self) -> str:
        skill = self._resolve_skill()
        base = super()._system_prompt()
        if skill is None:
            return base + " You are a Malaysian legal domain specialist. Use tools to ground answers in authorities."
        parts = [base]
        parts.append(f"You are {skill.name}, a Malaysian legal domain specialist.")
        if skill.description:
            parts.append(f"Domain: {skill.description}")
        if skill.system_prompt:
            parts.append(skill.system_prompt)
        if skill.when_to_use:
            parts.append(f"When to use: {skill.when_to_use}")
        if skill.rules:
            parts.append("Rules: " + "; ".join(skill.rules))
        if skill.knowledge_as_of:
            parts.append(f"Knowledge as of: {skill.knowledge_as_of}. Verify current law before final advice.")
        parts.append(
            "When done, return done=true with a finding containing answer, citations, confidenceScore, "
            "requiresLawyerReview, ethicsNotice, and any domain-specific structured fields."
        )
        return " ".join(p.strip() for p in parts if p and p.strip())

    async def run(self, *, matter_id: uuid.UUID, goal: str, run_id: uuid.UUID) -> AgentResult:
        input_data: dict[str, Any]
        try:
            parsed = json.loads(goal)
            input_data = parsed if isinstance(parsed, dict) else {"query": str(goal)}
        except json.JSONDecodeError:
            input_data = {"query": goal}

        skill = self._resolve_skill()
        settings = get_settings()
        router = LLMRouter(
            small=TGIClient(
                base_url=settings.tgi_small_url,
                model_name=settings.small_model_name,
                api_key=settings.tgi_api_key or settings.ollama_api_key,
            ),
            large=TGIClient(
                base_url=settings.tgi_large_url,
                model_name=settings.large_model_name,
                api_key=settings.tgi_api_key or settings.ollama_api_key,
            ),
        )
        tool_registry = MCPToolRegistry(
            default_timeout_s=shared_registry.default_timeout_s,
            settings=shared_registry.settings,
        )
        allowed = self._allowed_actions_for_skill(skill)
        specialization = self._system_prompt()

        async with get_sessionmaker()() as session:
            async with session.begin():
                await session.execute(
                    text("SELECT set_config('app.matter_id', :mid, true)"),
                    {"mid": str(matter_id)},
                )
                register_all_tools(tool_registry, session)
                available = set(tool_registry._tools.keys())
                effective_allowed = allowed & available if allowed else available
                if not effective_allowed:
                    effective_allowed = available
                runner = AgentRunner(
                    router=router,
                    tool_registry=tool_registry,
                    max_steps=self.max_steps,
                    escalate_at_severity=self.escalate_at_severity,
                    default_model_role=self.default_model_role,
                )
                result = await runner.run(
                    agent_type=self.agent_type,
                    matter_id=matter_id,
                    goal=json.dumps(input_data, default=str),
                    run_id=run_id,
                    specialization=specialization,
                    allowed_actions=effective_allowed,
                )
        return result
