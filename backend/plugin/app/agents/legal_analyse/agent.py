from app.agents.base import AgentResult, LegalAgent, Severity
from app.agents.legal_analyse.schema import LegalAnalyseInput


class LegalAnalyseAgent(LegalAgent):
    agent_type = "legal-analyse"
    allowed_actions = {"search_cases", "lookup_citation", "fetch_source_paragraph", "analyze_legal_issue", "report_finding"}
    escalate_at_severity = Severity.medium

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You provide comprehensive legal analysis of Malaysian cases. "
            + "Use tools to retrieve authorities and analyze legal issues. "
            + "When done, return done=true with finding containing caseType, jurisdiction, legalIssues, applicableLaw, ratioDecidendi, winProbability, confidenceScore, strengthsWeaknesses, recommendations."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        import json
        from typing import Any

        input_data: dict[str, Any]
        try:
            parsed = json.loads(goal)
            input_data = parsed if isinstance(parsed, dict) else {"facts": str(goal)}
        except json.JSONDecodeError:
            input_data = {"facts": goal}

        LegalAnalyseInput(**input_data)

        # Use the real LLM + tool execution loop; no hardcoded mock findings.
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
                from sqlalchemy import text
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
                    specialization="Provide comprehensive legal analysis of Malaysian cases. Use tools to retrieve authorities.",
                    allowed_actions=set(tool_registry._tools.keys()),
                )
        return result