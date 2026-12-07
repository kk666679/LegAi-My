import time

from app.agents.base import AgentResult, LegalAgent, Severity
from app.agents.legal_conveyancing.schema import ConveyancingInputSchema


class LegalConveyancingAgent(LegalAgent):
    agent_type = "legal-conveyancing"
    allowed_actions = {"search_cases", "lookup_citation", "fetch_source_paragraph", "report_finding"}
    escalate_at_severity = Severity.medium

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You are a Malaysia conveyancing & property law expert. "
            + "Use tools to retrieve authorities and analyze conveyancing queries. "
            + "When done, return done=true with finding containing answer, citations, confidenceScore, requiresLawyerReview, ethicsNotice, traceId, processingTimeMs."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        import json
        from typing import Any

        input_data: dict[str, Any]
        try:
            parsed = json.loads(goal)
            input_data = parsed if isinstance(parsed, dict) else {"query": str(goal)}
        except json.JSONDecodeError:
            input_data = {"query": goal}

        ConveyancingInputSchema(**input_data)
        time.time()

        # Use real LLM + tool execution loop; no hardcoded mock response.
        from sqlalchemy import text

        from app.agents.runner import AgentRunner
        from app.agents.tools import register_all_tools
        from app.core.config import get_settings
        from app.core.db import get_sessionmaker
        from app.llm.tgi import LLMRouter, TGIClient
        from app.mcp.registry import MCPToolRegistry
        from app.mcp.server import registry as shared_registry

        settings = get_settings()
        router = LLMRouter(
            small=TGIClient(base_url=settings.tgi_small_url, model_name=settings.small_model_name, api_key=settings.tgi_api_key or settings.ollama_api_key),
            large=TGIClient(base_url=settings.tgi_large_url, model_name=settings.large_model_name, api_key=settings.tgi_api_key or settings.ollama_api_key),
        )
        tool_registry = MCPToolRegistry(default_timeout_s=shared_registry.default_timeout_s, settings=shared_registry.settings)
        async with get_sessionmaker()() as session:
            async with session.begin():
                await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
                register_all_tools(tool_registry, session)
                runner = AgentRunner(
                    router=router,
                    tool_registry=tool_registry,
                    max_steps=20,
                    escalate_at_severity=Severity.medium,
                    default_model_role="large",
                )
                result = await runner.run(
                    agent_type=self.agent_type,
                    matter_id=matter_id,
                    goal=goal,
                    run_id=run_id,
                    specialization="Malaysia conveyancing & property law expert. Use tools to retrieve authorities and analyze conveyancing queries.",
                    allowed_actions=set(tool_registry._tools.keys()),
                )
        return result


class MalaysianConveyancingExpertAgent(LegalConveyancingAgent):
    """Alias for the 02_domains/core conveyancing skill ID."""

    agent_type = "malaysian-conveyancing-expert"
    skill_id = "malaysian-conveyancing-expert"