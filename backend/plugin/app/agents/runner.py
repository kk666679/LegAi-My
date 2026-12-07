from __future__ import annotations

import inspect
import json
import uuid
from dataclasses import dataclass
from typing import Any

from app.agents.base import AgentResult, Severity
from app.core.logging import get_logger
from app.llm.tgi import LLMRouter
from app.mcp.registry import MCPToolRegistry, ToolDef

log = get_logger(__name__)


@dataclass
class ToolSchema:
    name: str
    description: str
    input_schema: dict[str, Any]
    output_schema: dict[str, Any] | None = None
    write: bool = False
    requires_matter: bool = True
    executable: bool = True


class ToolRegistry:
    """Centralized tool registry with explicit schemas and permissions."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolDef] = {}
        self._schemas: dict[str, ToolSchema] = {}

    def register(self, tool: ToolDef, schema: ToolSchema) -> None:
        self._tools[tool.name] = tool
        self._schemas[tool.name] = schema

    def get_tool(self, name: str) -> ToolDef | None:
        return self._tools.get(name)

    def get_schema(self, name: str) -> ToolSchema | None:
        return self._schemas.get(name)

    def list_schemas(self) -> list[ToolSchema]:
        return list(self._schemas.values())

    def has(self, name: str) -> bool:
        return name in self._tools

    async def call(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        tool = self._tools.get(name)
        if tool is None:
            raise KeyError(f"Unknown tool: {name}")
        schema = self._schemas.get(name)
        if (schema is not None and not schema.executable) or tool.fn is None:
            raise RuntimeError(f"Tool '{name}' has no bound implementation")
        log.info("tool_call", tool=name, write=tool.write)
        result = tool.fn(args)
        if inspect.isawaitable(result):
            result = await result
        if not isinstance(result, dict):
            return {"result": result}
        return result

    def allowed_for_agent(self, agent_type: str) -> set[str]:
        return {name for name, schema in self._schemas.items() if not schema.write or agent_type in self._write_agents.get(name, set())}

    _write_agents: dict[str, set[str]] = {}


class _MCPRegistryAdapter:
    """Adapter: expose MCPToolRegistry through ToolRegistry interface."""

    def __init__(self, registry: MCPToolRegistry):
        self._registry = registry

    @property
    def _tools(self):
        return self._registry._tools

    def list_schemas(self):
        return [
            ToolSchema(name=t.name, description=t.description, input_schema={"type": "object"}, write=t.write, executable=t.fn is not None)
            for t in self._registry._tools.values()
        ]

    async def call(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        tool = self._registry._tools.get(name)
        if tool is None or tool.fn is None:
            raise RuntimeError(f"Tool '{name}' has no bound implementation")
        return await self._registry.call(name, args)


class AgentRunner:
    """Shared LLM + tool execution framework for all legal agents."""

    def __init__(
        self,
        *,
        router: LLMRouter,
        tool_registry: ToolRegistry | MCPToolRegistry,
        max_steps: int = 30,
        escalate_at_severity: Severity = Severity.medium,
        default_model_role: str = "large",
    ):
        self.router = router
        self.tool_registry = _MCPRegistryAdapter(tool_registry) if isinstance(tool_registry, MCPToolRegistry) else tool_registry
        self.max_steps = max_steps
        self.escalate_at_severity = escalate_at_severity
        self.default_model_role = default_model_role

    def _build_system_prompt(self, agent_type: str, specialization: str = "") -> str:
        from app.prompts import get_system_prompt

        prompt = get_system_prompt(agent_type, specialization=specialization)
        prompt += "\n\n## Available tools\n"
        for schema in self.tool_registry.list_schemas():
            prompt += f"- {schema.name}: {schema.description}\n"
        prompt += "\nReturn JSON with keys: done, action, args, finding, severity."
        return prompt

    async def run(
        self,
        *,
        agent_type: str,
        matter_id: uuid.UUID,
        goal: str,
        run_id: uuid.UUID,
        specialization: str = "",
        allowed_actions: set[str] | None = None,
    ) -> AgentResult:
        llm = self.router.for_role(self.default_model_role)
        state: dict[str, Any] = {
            "matter_id": str(matter_id),
            "goal": goal,
            "system": self._build_system_prompt(agent_type, specialization),
            "messages": [{"role": "user", "content": goal}],
            "tokens_used": 0,
        }
        findings: list[dict[str, Any]] = []
        citations: list[dict[str, Any]] = []
        severity = Severity.low
        steps = 0

        action_space = set(allowed_actions) if allowed_actions else self.tool_registry._tools.keys()

        try:
            while steps < self.max_steps:
                steps += 1

                schema = {
                    "type": "object",
                    "properties": {
                        "done": {"type": "boolean"},
                        "action": {"type": "string"},
                        "args": {"type": "object"},
                        "finding": {"type": "object"},
                        "severity": {"type": "string"},
                    },
                    "required": ["done", "action", "args"],
                }

                decision = await llm.json_chat(
                    system=state["system"],
                    messages=state["messages"],
                    schema=schema,
                    temperature=0.1,
                    max_tokens=1200,
                )
                usage = decision.get("_usage") or {}
                state["tokens_used"] += int(usage.get("total_tokens", 0) or 0)

                if decision.get("done"):
                    finding = decision.get("finding")
                    if finding:
                        findings.append(finding)
                        severity = self._max_severity(severity, finding.get("severity"))
                    break

                action_name = decision.get("action", "")
                if not action_name:
                    findings.append({"type": "error", "severity": "medium", "detail": "Missing action"})
                    severity = self._max_severity(severity, "medium")
                    break

                if action_name not in action_space:
                    log.warning("action_denied", agent=agent_type, action=action_name)
                    findings.append({"type": "error", "severity": "medium", "detail": f"Action not permitted: {action_name}"})
                    severity = self._max_severity(severity, "medium")
                    break

                try:
                    observation = await self.tool_registry.call(action_name, decision.get("args", {}) or {})
                except Exception as e:
                    log.exception("tool_execution_failed", tool=action_name)
                    findings.append({"type": "error", "severity": "high", "detail": f"Tool {action_name} failed: {e}"})
                    severity = self._max_severity(severity, "high")
                    break

                state["messages"].append({"role": "assistant", "content": json.dumps(decision)})
                state["messages"].append({"role": "tool", "name": action_name, "content": json.dumps(observation)})

                finding = decision.get("finding")
                if finding:
                    findings.append(finding)
                    severity = self._max_severity(severity, finding.get("severity"))
                citations.extend(observation.get("citations", []) or [])

            needs_review = severity.rank >= self.escalate_at_severity.rank or bool(findings)
            return AgentResult(
                run_id=run_id,
                agent_type=agent_type,
                findings=findings,
                citations=citations,
                needs_human_review=needs_review,
                severity=severity,
                tokens_used=int(state["tokens_used"]),
                steps=steps,
                draft_only=True,
            )
        except Exception:
            log.exception("agent_run_failed", agent=agent_type, run_id=str(run_id))
            raise

    def _max_severity(self, current: Severity, candidate: str | None) -> Severity:
        if not candidate:
            return current
        try:
            cand = Severity(str(candidate).lower())
        except Exception:
            return current
        return cand if cand.rank > current.rank else current


def build_default_tool_registry() -> ToolRegistry:
    """Build the default tool registry with all legal tools."""
    registry = ToolRegistry()

    # Legal DB tools
    registry.register(
        ToolDef("search_statutes", "Search statutes/regulations in PostgreSQL legal corpus", None, write=False),
        ToolSchema("search_statutes", "Search statutes/regulations", {"type": "object", "properties": {"query": {"type": "string"}, "jurisdiction": {"type": "string"}, "language": {"type": "string"}, "limit": {"type": "integer"}}, "required": ["query"]}, write=False),
    )

    registry.register(
        ToolDef("lookup_citation", "Lookup citation/source in legal_document", None, write=False),
        ToolSchema("lookup_citation", "Lookup citation", {"type": "object", "properties": {"citation": {"type": "string"}}, "required": ["citation"]}, write=False),
    )

    registry.register(
        ToolDef("fetch_source_paragraph", "Fetch source paragraph/chunk for citation verification", None, write=False),
        ToolSchema("fetch_source_paragraph", "Fetch source paragraph", {"type": "object", "properties": {"doc_id": {"type": "integer"}, "paragraph": {"type": "string"}, "page": {"type": "integer"}}, "required": ["doc_id"]}, write=False),
    )

    registry.register(
        ToolDef("compare_holding_to_claim", "Compare source excerpt against claim", None, write=False),
        ToolSchema("compare_holding_to_claim", "Compare holding to claim", {"type": "object", "properties": {"claim": {"type": "string"}, "excerpt": {"type": "string"}}, "required": ["claim", "excerpt"]}, write=False),
    )

    registry.register(
        ToolDef("report_finding", "Record a structured verification finding", None, write=True),
        ToolSchema("report_finding", "Report finding", {"type": "object", "properties": {"finding": {"type": "object"}}, "required": ["finding"]}, write=True),
    )

    # Hybrid search
    registry.register(
        ToolDef("pg_hybrid_search", "Hybrid (lexical + dense) search over legal_chunk", None, write=False),
        ToolSchema("pg_hybrid_search", "Hybrid search", {"type": "object", "properties": {"query": {"type": "string"}, "matter_id": {"type": "string"}, "jurisdiction": {"type": "string"}, "limit": {"type": "integer"}}, "required": ["query"]}, write=False),
    )

    # Citation trace
    registry.register(
        ToolDef("pg_citation_trace", "Trace citation lineage via recursive CTE", None, write=False),
        ToolSchema("pg_citation_trace", "Citation trace", {"type": "object", "properties": {"doc_id": {"type": "integer"}, "source_id": {"type": "string"}, "citation": {"type": "string"}, "matter_id": {"type": "string"}, "max_depth": {"type": "integer"}}, "required": []}, write=False),
    )

    # Statute currency
    registry.register(
        ToolDef("pg_statute_currency", "Check currency of a statute/document", None, write=False),
        ToolSchema("pg_statute_currency", "Statute currency", {"type": "object", "properties": {"source_id": {"type": "string"}, "citation": {"type": "string"}, "matter_id": {"type": "string"}}, "required": []}, write=False),
    )

    # KB tools
    registry.register(
        ToolDef("kb_search", "Search Malaysian legal KB sections", None, write=False),
        ToolSchema("kb_search", "KB search", {"type": "object", "properties": {"query": {"type": "string"}, "kb_id": {"type": "string"}, "jurisdiction": {"type": "string"}, "verified_only": {"type": "boolean"}, "limit": {"type": "integer"}}, "required": ["query"]}, write=False),
    )

    registry.register(
        ToolDef("kb_get_section", "Get KB section by number or ID", None, write=False),
        ToolSchema("kb_get_section", "Get KB section", {"type": "object", "properties": {"section_no": {"type": "integer"}, "section_id": {"type": "string"}, "kb_id": {"type": "string"}}, "required": []}, write=False),
    )

    # Acts tools
    registry.register(
        ToolDef("search_acts", "Semantic search across Malaysian Acts", None, write=False),
        ToolSchema("search_acts", "Search Acts", {"type": "object", "properties": {"query": {"type": "string"}, "limit": {"type": "integer"}}, "required": ["query"]}, write=False),
    )

    return registry