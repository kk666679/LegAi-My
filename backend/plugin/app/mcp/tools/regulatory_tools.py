from __future__ import annotations

from app.mcp.registry import MCPToolRegistry, ToolDef
from app.mcp.services.regulatory_service import RegulatoryService


def register_regulatory_tools(registry: MCPToolRegistry, service: RegulatoryService | None = None) -> None:
    svc = service or RegulatoryService()

    async def regulatory_search(args):
        return await svc.search(
            query=str(args.get("query", "")),
            jurisdiction=str(args.get("jurisdiction", "MY")),
            in_force_only=bool(args.get("in_force_only", True)),
            limit=int(args.get("limit", 10)),
        )

    registry.register(ToolDef(
        name="regulatory.search",
        description="Search statutes/regulations with in-force filtering.",
        fn=regulatory_search,
        category="regulatory",
        input_schema={"type": "object", "properties": {"query": {"type": "string"}, "jurisdiction": {"type": "string"}, "in_force_only": {"type": "boolean"}, "limit": {"type": "integer"}}, "required": ["query"]},
    ))
