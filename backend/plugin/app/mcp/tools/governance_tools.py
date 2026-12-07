from __future__ import annotations

from app.mcp.registry import MCPToolRegistry, ToolDef
from app.mcp.services.governance_service import GovernanceService


def register_governance_tools(registry: MCPToolRegistry, service: GovernanceService | None = None) -> None:
    svc = service or GovernanceService()

    async def governance_evaluate(args):
        return await svc.evaluate(
            action=str(args.get("action", "")),
            resource=str(args.get("resource", "")),
            actor_id=args.get("actor_id"),
            matter_id=args.get("matter_id"),
        )

    registry.register(ToolDef(
        name="governance.evaluate",
        description="Evaluate governance/policy decision for an action/resource.",
        fn=governance_evaluate,
        category="governance",
        input_schema={"type": "object", "properties": {"action": {"type": "string"}, "resource": {"type": "string"}, "actor_id": {"type": "string"}, "matter_id": {"type": "string"}}, "required": ["action", "resource"]},
    ))
