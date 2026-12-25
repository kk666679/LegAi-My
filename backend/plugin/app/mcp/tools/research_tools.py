from __future__ import annotations

from app.mcp.registry import MCPToolRegistry, ToolDef
from app.mcp.services.research_service import ResearchService


def register_research_tools(registry: MCPToolRegistry, service: ResearchService | None = None) -> None:
    svc = service or ResearchService(audit=getattr(registry, "audit", None))

    async def research_search(args):
        return await svc.search(
            query=str(args.get("query", "")),
            matter_id=args.get("matter_id"),
            jurisdiction=str(args.get("jurisdiction", "MY")),
            limit=int(args.get("limit", 10)),
            actor_id=str(args.get("actor_id")) if args.get("actor_id") is not None else None,
            tenant_id=str(args.get("tenant_id")) if args.get("tenant_id") is not None else None,
        )

    registry.register(ToolDef(
        name="research.search",
        description="Matter-aware legal research search over PostgreSQL legal chunks.",
        fn=research_search,
        category="research",
        requires_matter=True,
        input_schema={"type": "object", "properties": {"query": {"type": "string"}, "matter_id": {"type": "string"}, "jurisdiction": {"type": "string"}, "limit": {"type": "integer"}}, "required": ["query"]},
    ))
