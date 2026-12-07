from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel
from sqlalchemy import text

from app.agents.base import AgentResult, LegalAgent, Severity
from app.core.db import get_sessionmaker


class StepResult(BaseModel):
    step: str
    status: str
    startedAt: str
    completedAt: str | None = None
    duration: float | None = None
    output: Any | None = None
    error: str | None = None


class LegalOrchestrateAgent(LegalAgent):
    agent_type = "legal-orchestrate"
    allowed_actions = {"privacy_check", "classification", "retrieve", "analyze", "risk_assessment", "generate_documents", "compliance_check", "report_finding"}
    escalate_at_severity = Severity.medium
    max_steps = 10

    def _system_prompt(self) -> str:
        return (
            super()._system_prompt()
            + " You coordinate DB-backed legal workflow steps. "
            + "Do not fabricate step outputs; report observed results/errors."
        )

    async def run(self, *, matter_id, goal: str, run_id) -> AgentResult:
        try:
            input_data = json.loads(goal)
        except json.JSONDecodeError:
            input_data = {"workflow": "full-case", "input": {"query": goal}}
        workflow_start = datetime.now(UTC)
        execution_id = f"wf_{int(workflow_start.timestamp())}_{uuid.uuid4().hex[:6]}"
        results: list[StepResult] = []

        async def execute_step(step: str, handler):
            started = datetime.now(UTC)
            sr = StepResult(step=step, status="running", startedAt=started.isoformat())
            results.append(sr)
            try:
                out = await handler()
                done = datetime.now(UTC)
                sr.status = "completed"
                sr.completedAt = done.isoformat()
                sr.duration = (done - started).total_seconds()
                sr.output = out
                return out
            except Exception as e:
                done = datetime.now(UTC)
                sr.status = "failed"
                sr.completedAt = done.isoformat()
                sr.duration = (done - started).total_seconds()
                sr.error = str(e)
                return {"error": str(e)}

        query = str((input_data.get("input") or {}).get("query") or goal)
        async with get_sessionmaker()() as session:
            await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})

            async def privacy():
                # real PII regex check over goal/query text only (no external claim)
                import re
                pii = []
                if re.search(r"\b\d{6}-\d{2}-\d{4}\b", query):
                    pii.append("my_ic")
                if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", query):
                    pii.append("email")
                return {"piiDetected": bool(pii), "detectedTypes": pii, "scope": "input_text_only"}

            async def classification():
                q = query.lower()
                category = "general"
                for k, v in {"employment": "employment", "contract": "contract", "property": "conveyancing", "pdpa": "privacy", "criminal": "criminal"}.items():
                    if k in q:
                        category = v
                        break
                return {"category": category, "confidence": "heuristic", "jurisdiction": "MY"}

            async def retrieve():
                rows = (await session.execute(text(
                    """
                    SELECT d.id, d.title, d.citation, d.source_id, d.doc_type
                    FROM legal_platform.legal_chunk c
                    JOIN legal_platform.legal_document d ON d.id=c.document_id
                    WHERE c.search_tsv @@ plainto_tsquery('simple', :q)
                    ORDER BY ts_rank(c.search_tsv, plainto_tsquery('simple', :q)) DESC
                    LIMIT 5
                    """
                ), {"q": query})).mappings().all()
                return {"count": len(rows), "authorities": [dict(r) for r in rows]}

            async def risk():
                failed = (await session.execute(text("SELECT count(*) FROM legal_platform.agent_runs WHERE matter_id=CAST(:mid AS uuid) AND status='failed'"), {"mid": str(matter_id)})).scalar_one()
                docs = (await session.execute(text("SELECT count(*) FROM legal_platform.document_records WHERE matter_id=CAST(:mid AS uuid)"), {"mid": str(matter_id)})).scalar_one()
                level = "high" if int(failed) > 0 else ("medium" if int(docs) == 0 else "low")
                return {"level": level, "failed_runs": int(failed), "document_records": int(docs)}

            async def compliance():
                return {"draft_only": True, "human_review_required": True, "citation_gate": "required_before_external_output"}

            workflow = {
                "privacy": await execute_step("privacy", privacy),
                "classification": await execute_step("classification", classification),
                "retrieve": await execute_step("retrieve", retrieve),
                "risk": await execute_step("risk", risk),
                "compliance": await execute_step("compliance", compliance),
            }

        completed_at = datetime.now(UTC)
        failed = [r for r in results if r.status == "failed"]
        finding = {
            "results": {
                "status": "failed" if failed else "completed",
                "executionId": execution_id,
                "summary": f"{len(results)-len(failed)}/{len(results)} steps completed",
                "workflow": workflow,
            },
            "duration": (completed_at - workflow_start).total_seconds(),
            "steps": [r.step for r in results],
            "telemetry": {
                "startedAt": workflow_start.isoformat(),
                "completedAt": completed_at.isoformat(),
                "totalSteps": len(results),
                "successfulSteps": len(results) - len(failed),
            },
            "trace": [r.model_dump() for r in results],
            "draft_only": True,
        }
        return AgentResult(
            run_id=run_id,
            agent_type=self.agent_type,
            findings=[finding],
            citations=[],
            needs_human_review=True,
            severity=Severity.medium if failed else Severity.low,
            tokens_used=0,
            steps=len(results),
            draft_only=True,
        )
