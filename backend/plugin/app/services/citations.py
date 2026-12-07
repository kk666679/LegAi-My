from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.citation_verifier import CitationVerifier
from app.agents.tools import register_all_tools
from app.core.config import get_settings
from app.core.logging import get_logger
from app.llm.tgi import LLMRouter, TGIClient
from app.mcp.registry import MCPToolRegistry
from app.services.audit import append_audit_event

log = get_logger(__name__)
settings = get_settings()


@dataclass
class CitationVerificationResult:
    citation: str
    claim: str
    exists: bool
    on_point: bool | None
    in_force: bool | None
    hallucinated: bool
    severity: str
    source_excerpt: str | None
    verification_status: str  # verified | partial | unverified | contradicted


class CitationVerificationService:
    """Fail-closed citation verification pipeline gate."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.router = LLMRouter(
            small=TGIClient(base_url=settings.tgi_small_url, model_name=settings.small_model_name, api_key=settings.tgi_api_key or settings.ollama_api_key),
            large=TGIClient(base_url=settings.tgi_large_url, model_name=settings.large_model_name, api_key=settings.tgi_api_key or settings.ollama_api_key),
        )

    async def verify_findings(self, matter_id: UUID, findings: list[dict], run_id: UUID) -> tuple[list[CitationVerificationResult], bool]:
        """
        Verify all citations in findings. Returns verification results and whether all passed.
        Fail-closed: any unverified/contradicted citation causes overall failure.
        """
        from app.mcp.server import registry as shared_registry
        tool_registry = MCPToolRegistry(default_timeout_s=shared_registry.default_timeout_s, settings=shared_registry.settings)
        register_all_tools(tool_registry, self.session)

        results = []
        all_verified = True
        try:
            verifier = CitationVerifier(llm=self.router.for_role("small"), tools=tool_registry)
        except Exception as e:
            log.warning("citation_verifier_init_failed", error=str(e))
            # fail-closed
            for finding in findings:
                for cit in (finding.get("citations") or []):
                    c = cit.get("citation") or cit.get("source_id") if isinstance(cit, dict) else str(cit)
                    if c:
                        results.append(CitationVerificationResult(citation=str(c), claim=str(finding.get("claim") or finding.get("summary") or ""), exists=False, on_point=None, in_force=None, hallucinated=True, severity="high", source_excerpt=None, verification_status="unverified"))
            return results, False

        for finding in findings:
            # Extract citations from finding
            citations = finding.get("citations", [])
            if isinstance(citations, list):
                for cit in citations:
                    if isinstance(cit, dict):
                        citation = cit.get("citation") or cit.get("source_id")
                        claim = finding.get("claim") or finding.get("answer") or finding.get("summary") or ""
                    else:
                        citation = str(cit)
                        claim = finding.get("claim") or finding.get("answer") or finding.get("summary") or ""
                    if citation:
                        result = await self._verify_single(matter_id, claim, citation, run_id, verifier)
                        results.append(result)
                        if result.verification_status not in ("verified", "partial"):
                            all_verified = False

            # Also check for inline citations in text fields
            text_fields = ["answer", "summary", "analysis", "claim", "finding"]
            for field in text_fields:
                text = finding.get(field, "")
                if text:
                    # Extract citation patterns like [2020] 3 MLJ 100 or (2020) 4 CLJ 500
                    import re
                    cites = re.findall(r'\[\d{4}\]\s+\d+\s+[A-Z]+\s+\d+|\(\d{4}\)\s+\d+\s+[A-Z]+\s+\d+', text)
                    for citation in cites:
                        result = await self._verify_single(matter_id, text, citation, run_id, verifier)
                        results.append(result)
                        if result.verification_status not in ("verified", "partial"):
                            all_verified = False

        if not results:
            # No citations detected - fail closed as draft/unverified.
            return [], False
        return results, all_verified

    async def _verify_single(self, matter_id: UUID, claim: str, citation: str, run_id: UUID, verifier: CitationVerifier) -> CitationVerificationResult:
        """Verify a single claim-citation pair. DB-first; LLM verification is best-effort."""
        # DB-first verification: check corpus presence
        try:
            row = (await self.session.execute(text(
                """
                SELECT id, source_id, citation, title, in_force, left(body, 400) AS excerpt, meta
                FROM legal_platform.legal_document
                WHERE citation = :c OR source_id = :c
                ORDER BY id DESC LIMIT 1
                """
            ), {"c": citation})).mappings().first()
        except Exception:
            row = None

        if row:
            return CitationVerificationResult(
                citation=citation,
                claim=claim,
                exists=True,
                on_point=None,
                in_force=bool(row.get("in_force", True)),
                hallucinated=False,
                severity="low" if row.get("in_force", True) else "medium",
                source_excerpt=(row.get("excerpt") or "")[:400],
                verification_status="partial",
            )

        # Not found in DB - attempt LLM verifier only if explicitly configured; otherwise fail-closed.
        from app.core.config import get_settings
        s = get_settings()
        llm_configured = bool(getattr(s, "tgi_small_url", None)) and str(getattr(s, "tgi_small_url", "")).strip() not in {"", "http://localhost:8081/v1"}
        if not llm_configured:
            return CitationVerificationResult(
                citation=citation,
                claim=claim,
                exists=False,
                on_point=None,
                in_force=None,
                hallucinated=True,
                severity="high",
                source_excerpt=None,
                verification_status="unverified",
            )
        try:
            result = await verifier.verify(matter_id=matter_id, claim=claim, citation=citation, run_id=run_id)
            return CitationVerificationResult(
                citation=citation,
                claim=claim,
                exists=result.get("valid", False),
                on_point=result.get("on_point"),
                in_force=result.get("in_force"),
                hallucinated=result.get("hallucinated", True),
                severity=result.get("severity", "high"),
                source_excerpt=result.get("source_excerpt"),
                verification_status=self._status_from_result(result),
            )
        except Exception as e:
            log.warning("citation_llm_verification_unavailable", citation=citation, error=str(e))
            return CitationVerificationResult(
                citation=citation,
                claim=claim,
                exists=False,
                on_point=None,
                in_force=None,
                hallucinated=True,
                severity="high",
                source_excerpt=None,
                verification_status="unverified",
            )

    def _status_from_result(self, result: dict) -> str:
        if result.get("hallucinated"):
            return "unverified"
        if result.get("valid") and result.get("on_point") and result.get("in_force"):
            return "verified"
        if result.get("valid") and (result.get("on_point") or result.get("in_force")):
            return "partial"
        if result.get("valid") and not result.get("on_point"):
            return "contradicted"
        return "unverified"


class CitationGate:
    """Mandatory citation verification gate for agent outputs."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.service = CitationVerificationService(session)

    async def apply(self, matter_id: UUID, findings: list[dict], run_id: UUID) -> tuple[list[dict], bool]:
        """
        Apply citation verification to findings.
        Returns modified findings with verification metadata and whether gate passed.
        """
        if not findings:
            return findings, True

        try:
            verification_results, all_passed = await self.service.verify_findings(matter_id, findings, run_id)
        except Exception as e:
            log.warning("citation_verification_unavailable", error=str(e))
            # Fail-closed: cannot verify => draft only, not passed
            verification_results = []
            all_passed = False
            for finding in findings:
                finding["citation_verification"] = {"results": [], "all_passed": False, "error": str(e)}
                finding["draft_only"] = True
            await append_audit_event(
                self.session,
                event_type="citation_verification_unavailable",
                actor_id="system",
                matter_id=matter_id,
                run_id=run_id,
                payload={"error": str(e), "gate_passed": False},
            )
            return findings, False

        # Add verification metadata to findings
        verified_findings = []
        for finding in findings:
            finding_citations = finding.get("citations", [])
            if isinstance(finding_citations, list):
                # Add verification results for each citation
                for i, cit in enumerate(finding_citations):
                    if isinstance(cit, dict):
                        cit_str = cit.get("citation") or cit.get("source_id")
                    else:
                        cit_str = str(cit)
                    # Match verification result
                    vr = next((r for r in verification_results if r.citation == cit_str), None)
                    if vr:
                        finding_citations[i] = {
                            **cit,
                            "verified": vr.verification_status,
                            "verification_details": {
                                "exists": vr.exists,
                                "on_point": vr.on_point,
                                "in_force": vr.in_force,
                                "hallucinated": vr.hallucinated,
                                "severity": vr.severity,
                            }
                        }

            finding["citation_verification"] = {
                "results": [
                    {
                        "citation": vr.citation,
                        "status": vr.verification_status,
                        "exists": vr.exists,
                        "on_point": vr.on_point,
                        "in_force": vr.in_force,
                        "hallucinated": vr.hallucinated,
                        "severity": vr.severity,
                    }
                    for vr in verification_results
                ],
                "all_passed": all_passed,
            }
            finding["draft_only"] = not all_passed
            verified_findings.append(finding)

        # Log verification outcome
        await append_audit_event(
            self.session,
            event_type="citation_verification",
            actor_id="system",
            matter_id=matter_id,
            run_id=run_id,
            payload={
                "total_citations": len(verification_results),
                "verified": sum(1 for r in verification_results if r.verification_status == "verified"),
                "partial": sum(1 for r in verification_results if r.verification_status == "partial"),
                "unverified": sum(1 for r in verification_results if r.verification_status == "unverified"),
                "contradicted": sum(1 for r in verification_results if r.verification_status == "contradicted"),
                "gate_passed": all_passed,
            },
        )

        return verified_findings, all_passed