from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from app.core.logging import get_logger
from app.core.metrics import AGENT_RUNS, AGENT_STEPS, AGENT_TOKENS

log = get_logger(__name__)


class Severity(StrEnum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"

    @property
    def rank(self) -> int:
        return {"low": 0, "medium": 1, "high": 2, "critical": 3}[self.value]


@dataclass
class Action:
    name: str
    args: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    run_id: uuid.UUID
    agent_type: str
    findings: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    needs_human_review: bool
    severity: Severity
    tokens_used: int
    steps: int
    draft_only: bool = True


class ActionSpace:
    def __init__(self, allowed: set[str]):
        self.allowed = set(allowed)

    def permits(self, action: Action) -> bool:
        return action.name in self.allowed


class LegalAgent:
    agent_type: str = "base"
    allowed_actions: set[str] = set()
    max_steps: int = 30
    escalate_at_severity: Severity = Severity.medium
    default_model_role: str = "large"

    def __init__(self, *, llm, tools, store=None, settings=None):
        self.llm = llm
        self.tools = tools
        self.store = store
        self.settings = settings
        self.space = ActionSpace(self.allowed_actions)

    async def _think(self, context: dict[str, Any]) -> dict[str, Any]:
        schema = {
            "type": "object",
            "properties": {
                "done": {"type": "boolean"},
                "action": {"type": "string"},
                "args": {"type": "object"},
                "finding": {"type": "object"},
                "severity": {"type": "string"},
            },
        }
        return await self.llm.json_chat(
            system=context["system"],
            messages=context["messages"],
            schema=schema,
            temperature=0.1,
            max_tokens=1200,
        )

    async def _act(self, action: Action) -> dict[str, Any]:
        if not self.space.permits(action):
            log.warning("action_denied", agent=self.agent_type, action=action.name)
            raise PermissionError(f"Action not permitted: {action.name}")
        return await self.tools.call(action.name, action.args)

    async def run(self, *, matter_id: uuid.UUID, goal: str, run_id: uuid.UUID) -> AgentResult:
        AGENT_RUNS.labels(agent_type=self.agent_type, status="started").inc()
        state: dict[str, Any] = {
            "matter_id": str(matter_id),
            "goal": goal,
            "system": self._system_prompt(),
            "messages": [{"role": "user", "content": goal}],
            "tokens_used": 0,
        }
        findings: list[dict[str, Any]] = []
        citations: list[dict[str, Any]] = []
        severity = Severity.low
        steps = 0

        try:
            while steps < self.max_steps:
                steps += 1
                decision = await self._think(state)
                usage = decision.get("_usage") or {}
                state["tokens_used"] += int(usage.get("total_tokens", 0) or 0)

                if decision.get("done"):
                    finding = decision.get("finding")
                    if finding:
                        findings.append(finding)
                        severity = self._max_severity(severity, finding.get("severity"))
                    break

                action = Action(name=decision.get("action", ""), args=decision.get("args", {}) or {})
                if not action.name:
                    findings.append({"type": "error", "severity": "medium", "detail": "Missing action"})
                    severity = self._max_severity(severity, "medium")
                    break

                observation = await self._act(action)
                state["messages"].append({"role": "assistant", "content": str(decision)})
                state["messages"].append({"role": "tool", "name": action.name, "content": str(observation)})

                finding = decision.get("finding")
                if finding:
                    findings.append(finding)
                    severity = self._max_severity(severity, finding.get("severity"))
                citations.extend(observation.get("citations", []) or [])

            needs_review = severity.rank >= self.escalate_at_severity.rank or bool(findings)
            AGENT_RUNS.labels(agent_type=self.agent_type, status="completed").inc()
            AGENT_STEPS.labels(agent_type=self.agent_type).observe(steps)
            AGENT_TOKENS.labels(agent_type=self.agent_type, model=self.default_model_role).inc(state["tokens_used"])
            return AgentResult(
                run_id=run_id,
                agent_type=self.agent_type,
                findings=findings,
                citations=citations,
                needs_human_review=needs_review,
                severity=severity,
                tokens_used=int(state["tokens_used"]),
                steps=steps,
                draft_only=True,
            )
        except Exception:
            AGENT_RUNS.labels(agent_type=self.agent_type, status="failed").inc()
            raise

    def _max_severity(self, current: Severity, candidate: str | None) -> Severity:
        if not candidate:
            return current
        try:
            cand = Severity(str(candidate).lower())
        except Exception:
            return current
        return cand if cand.rank > current.rank else current

    def _system_prompt(self) -> str:
        from app.prompts import get_system_prompt

        return get_system_prompt(self.agent_type)
