from __future__ import annotations

import inspect
import uuid
from datetime import UTC, datetime

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.registry import get_available_agent_types
from app.core.config import get_settings
from app.core.logging import get_logger
from app.llm.tgi import LLMRouter, TGIClient
from app.mcp.registry import MCPToolRegistry
from app.models.agent import AgentRun, AgentStep
from app.services.audit import append_audit_event
from app.services.citations import CitationGate

log = get_logger(__name__)


AGENT_CONFIG = {
    "citation_verifier": {"model_role": "small", "max_steps": 10, "escalate_at": "medium"},
    "legal-retrieve": {"model_role": "large", "max_steps": 15, "escalate_at": "low"},
    "legal-analyse": {"model_role": "large", "max_steps": 20, "escalate_at": "medium"},
    "legal-conveyancing": {"model_role": "large", "max_steps": 20, "escalate_at": "medium"},
    "legal-draft": {"model_role": "large", "max_steps": 15, "escalate_at": "low"},
    "legal-validate": {"model_role": "large", "max_steps": 10, "escalate_at": "medium"},
    "legal-debate": {"model_role": "large", "max_steps": 15, "escalate_at": "low"},
    "legal-privacy": {"model_role": "small", "max_steps": 5, "escalate_at": "low"},
    "legal-audit": {"model_role": "large", "max_steps": 10, "escalate_at": "high"},
    "legal-orchestrate": {"model_role": "large", "max_steps": 30, "escalate_at": "medium"},
    "master": {"model_role": "large", "max_steps": 10, "escalate_at": "low"},
    "legal-index": {"model_role": "large", "max_steps": 10, "escalate_at": "low"},
    "legal-monitor": {"model_role": "large", "max_steps": 10, "escalate_at": "low"},
    "legal-test": {"model_role": "large", "max_steps": 10, "escalate_at": "low"},
}


def _build_domain_agent_config() -> dict[str, dict[str, object]]:
    from app.agents.domain_registry import DOMAIN_AGENTS

    return {
        skill_id: {"model_role": "large", "max_steps": 20, "escalate_at": "medium"}
        for skill_id in DOMAIN_AGENTS
    }


def get_agent_config(agent_type: str) -> dict[str, object]:
    if agent_type in AGENT_CONFIG:
        return AGENT_CONFIG[agent_type]
    domain_cfg = _build_domain_agent_config()
    return domain_cfg.get(agent_type, {"model_role": "large", "max_steps": 30, "escalate_at": "medium"})


class AgentService:
    @staticmethod
    async def create_run(
        session: AsyncSession, *, matter_id: uuid.UUID, agent_type: str, goal: str, user: dict
    ) -> AgentRun:
        from app.agents.domain_registry import resolve_domain_skill_id

        canonical = resolve_domain_skill_id(agent_type)
        allowed = set(get_available_agent_types())
        if canonical not in allowed:
            raise ValueError(f"Unknown agent type: {agent_type}. Allowed: {sorted(allowed)}")

        # Defense-in-depth: service-level matter authorization for non-API callers.
        try:
            from app.core.rbac import require_matter_write

            await require_matter_write(matter_id, user, session)
        except Exception:
            # Preserve dev/local compatibility when caller has no request auth context.
            if not (str(user.get("id")) == "00000000-0000-0000-0000-000000000001" and user.get("role") == "dev"):
                raise

        run = AgentRun(
            matter_id=matter_id,
            agent_type=canonical,
            goal=goal,
            status="queued",
            created_by=str(user.get("id")) if user else None,
            draft_only=True,
        )
        session.add(run)
        await session.flush()
        await append_audit_event(
            session,
            event_type="agent_run_queued",
            actor_id=str(user.get("id")) if user else None,
            matter_id=matter_id,
            run_id=run.id,
            payload={"agent_type": agent_type, "goal": goal},
        )
        await session.commit()
        await session.refresh(run)
        return run

    @staticmethod
    async def get_run(session: AsyncSession, run_id: uuid.UUID) -> AgentRun | None:
        return (
            await session.execute(select(AgentRun).where(AgentRun.id == run_id))
        ).scalar_one_or_none()

    @staticmethod
    async def _dispatch_agent(
        *,
        session: AsyncSession,
        run: AgentRun,
        router: LLMRouter,
        tool_registry: MCPToolRegistry,
        config: dict,
    ):
        """Execute agent by type.

        Prefers DB-backed agent implementation; falls back to AgentRunner.
        """
        from app.agents.base import AgentResult
        from app.agents.domain_registry import DOMAIN_AGENTS, resolve_domain_skill_id
        from app.agents.runner import AgentRunner

        agent_map = {
            "legal-retrieve": "app.agents.legal_retrieve.agent.LegalRetrieveAgent",
            "legal-analyse": "app.agents.legal_analyse.agent.LegalAnalyseAgent",
            "legal-conveyancing": "app.agents.legal_conveyancing.agent.LegalConveyancingAgent",
            "legal-draft": "app.agents.legal_draft.agent.LegalDraftAgent",
            "legal-validate": "app.agents.legal_validate.agent.LegalValidateAgent",
            "legal-debate": "app.agents.legal_debate.agent.LegalDebateAgent",
            "legal-privacy": "app.agents.legal_privacy.agent.LegalPrivacyAgent",
            "legal-audit": "app.agents.legal_audit.agent.LegalAuditAgent",
            "legal-orchestrate": "app.agents.legal_orchestrate.agent.LegalOrchestrateAgent",
            "legal-index": "app.agents.legal_index.agent.LegalIndexAgent",
            "legal-monitor": "app.agents.legal_monitor.agent.LegalMonitorAgent",
            "legal-test": "app.agents.legal_test.agent.LegalTestAgent",
            "master": "app.agents.master.agent.MasterAgent",
            "citation_verifier": "app.agents.citation_verifier.CitationVerifier",
        }
        canonical = resolve_domain_skill_id(run.agent_type)
        if canonical in DOMAIN_AGENTS:
            cap = DOMAIN_AGENTS[canonical]
            pkg = cap.package.rsplit(".", 1)[-1]
            mod_name = f"app.agents.{pkg}.agent"
            # class name can be resolved from module by agent_type match after import
            agent_map.setdefault(canonical, mod_name + ":__domain__")
        path = agent_map.get(canonical) or agent_map.get(run.agent_type)
        if path:
            try:
                import importlib

                if path.endswith(":__domain__"):
                    mod_name = path.split(":", 1)[0]
                    mod = importlib.import_module(mod_name)
                    cls = None
                    for obj in mod.__dict__.values():
                        if isinstance(obj, type) and getattr(obj, "agent_type", None) == canonical:
                            cls = obj
                            break
                    if cls is None:
                        raise ImportError(f"No domain agent class for {canonical} in {mod_name}")
                else:
                    mod_name, cls_name = path.rsplit(".", 1)
                    mod = importlib.import_module(mod_name)
                    cls = getattr(mod, cls_name)
                agent = cls(
                    llm=router.for_role(config.get("model_role", "large")),
                    tools=tool_registry,
                )
                result = agent.run(matter_id=run.matter_id, goal=run.goal, run_id=run.id)
                if inspect.isawaitable(result):
                    result = await result
                if isinstance(result, AgentResult):
                    return result
            except Exception as exc:
                log.exception(
                    "agent_dispatch_failed_falling_back",
                    agent_type=run.agent_type,
                    error=str(exc),
                )
                # fall through to runner if agent impl fails unexpectedly

        from app.agents.base import Severity

        escalate = str(config.get("escalate_at", "medium")).lower()
        severity_map = {
            "low": Severity.low,
            "medium": Severity.medium,
            "high": Severity.high,
            "critical": Severity.critical,
        }
        runner = AgentRunner(
            router=router,
            tool_registry=tool_registry,
            max_steps=config.get("max_steps", 30),
            escalate_at_severity=severity_map.get(escalate, Severity.medium),
            default_model_role=config.get("model_role", "large"),
        )
        allowed = set(tool_registry._tools.keys())
        return await runner.run(
            agent_type=run.agent_type,
            matter_id=run.matter_id,
            goal=run.goal,
            run_id=run.id,
            specialization=f"Agent type: {run.agent_type}",
            allowed_actions=allowed,
        )

    @staticmethod
    async def execute_run(session: AsyncSession, run_id: uuid.UUID) -> AgentRun:
        run = await AgentService.get_run(session, run_id)
        if run is None:
            raise ValueError(f"Run not found: {run_id}")

        settings = get_settings()
        run.status = "running"
        run.started_at = datetime.now(UTC)
        await session.commit()

        router = LLMRouter(
            small=TGIClient(base_url=settings.tgi_small_url, model_name=settings.small_model_name, api_key=settings.tgi_api_key or settings.ollama_api_key),
            large=TGIClient(base_url=settings.tgi_large_url, model_name=settings.large_model_name, api_key=settings.tgi_api_key or settings.ollama_api_key),
        )

        try:
            async with session.begin():
                await session.execute(
                    text("SELECT set_config('app.matter_id', :mid, true)"),
                    {"mid": str(run.matter_id)},
                )

                from app.mcp.server import registry as shared_registry
                # Use a request-scoped registry bound to this DB session.
                tool_registry = MCPToolRegistry(default_timeout_s=shared_registry.default_timeout_s, settings=shared_registry.settings)
                from app.agents.tools import register_all_tools
                register_all_tools(tool_registry, session)

                config = get_agent_config(run.agent_type)

                result = await AgentService._dispatch_agent(
                    session=session,
                    run=run,
                    router=router,
                    tool_registry=tool_registry,
                    config=config,
                )

                # Mandatory citation verification gate
                citation_gate = CitationGate(session)
                verified_findings, citations_passed = await citation_gate.apply(
                    run.matter_id, result.findings, run.id
                )

                for i, finding in enumerate(verified_findings, start=1):
                    session.add(
                        AgentStep(
                            run_id=run.id,
                            step_no=i,
                            action_name="finding",
                            action_args={},
                            observation={},
                            finding=finding,
                            severity=(
                                finding.get("severity", "low")
                                if isinstance(finding, dict)
                                else "low"
                            ),
                            tokens_used=0,
                        )
                    )

                from app.core.metrics import AGENT_RUNS, AGENT_STEPS, AGENT_TOKENS

                run.status = "completed"
                run.severity = result.severity.value
                run.needs_human_review = result.needs_human_review or not citations_passed
                run.tokens_used = result.tokens_used
                run.steps_count = result.steps
                run.result = {
                    "findings": verified_findings,
                    "citations": result.citations,
                    "draft_only": result.draft_only or not citations_passed,
                    "citation_verification_passed": citations_passed,
                }
                run.completed_at = datetime.now(UTC)
                AGENT_RUNS.labels(agent_type=run.agent_type, status="completed").inc()
                AGENT_STEPS.labels(agent_type=run.agent_type).observe(float(result.steps))
                AGENT_TOKENS.labels(agent_type=run.agent_type, model=str(config.get("model_role", "unknown"))).inc(max(0, int(result.tokens_used or 0)))
                await append_audit_event(
                    session,
                    event_type="agent_run_completed",
                    actor_id=run.created_by,
                    matter_id=run.matter_id,
                    run_id=run.id,
                    payload={
                        "status": run.status,
                        "severity": run.severity,
                        "needs_human_review": run.needs_human_review,
                        "draft_only": True,
                    },
                )
            await session.refresh(run)
            return run
        except Exception as exc:
            run_id_str = str(run_id)
            run_matter_id = getattr(run, "matter_id", None)
            run_created_by = getattr(run, "created_by", None)
            log.exception("agent_run_failed", run_id=run_id_str)
            try:
                from app.core.metrics import AGENT_RUNS

                AGENT_RUNS.labels(agent_type=getattr(run, "agent_type", "unknown"), status="failed").inc()
            except Exception:
                pass
            try:
                await session.rollback()
            except Exception:
                pass
            # Re-fetch after rollback to avoid expired/lazy state issues.
            run = await AgentService.get_run(session, run_id)
            if run is None:
                raise
            run.status = "failed"
            run.error = str(exc)[:4000]
            run.completed_at = datetime.now(UTC)
            session.add(run)
            try:
                await append_audit_event(
                    session,
                    event_type="agent_run_failed",
                    actor_id=run_created_by,
                    matter_id=run_matter_id or run.matter_id,
                    run_id=run.id,
                    payload={"error": str(exc)[:2000]},
                )
            except Exception:
                log.warning("agent_run_failed_audit_write_failed", run_id=run_id_str)
            await session.commit()
            await session.refresh(run)
            raise