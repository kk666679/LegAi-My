from __future__ import annotations

from app.mcp.registry import MCPToolRegistry, ToolDef
from app.mcp.services.compliance_service import ComplianceService


def register_compliance_tools(registry: MCPToolRegistry, service: ComplianceService | None = None) -> None:
    svc = service or ComplianceService()

    async def compliance_hitl(args):
        return await svc.check_hitl(
            domain=str(args.get("domain", "")),
            action=str(args.get("action", "")),
            matter_id=args.get("matter_id"),
        )

    registry.register(ToolDef(
        name="compliance.hitl_check",
        description="Fail-closed HITL/compliance baseline check for a domain/action.",
        fn=compliance_hitl,
        category="compliance",
        input_schema={"type": "object", "properties": {"domain": {"type": "string"}, "action": {"type": "string"}, "matter_id": {"type": "string"}}, "required": ["domain", "action"]},
    ))
