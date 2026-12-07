from __future__ import annotations

from app.mcp.registry import MCPToolRegistry, ToolDef
from app.mcp.services.drafting_service import DraftingService


def register_drafting_tools(registry: MCPToolRegistry, service: DraftingService | None = None) -> None:
    svc = service or DraftingService()

    async def drafting_scaffold(args):
        return await svc.draft(
            instruction=str(args.get("instruction", "")),
            document_type=str(args.get("document_type", "memo")),
            matter_id=args.get("matter_id"),
            jurisdiction=str(args.get("jurisdiction", "MY")),
        )

    registry.register(ToolDef(
        name="drafting.scaffold",
        description="Create a draft-only legal drafting scaffold with verification checklist.",
        fn=drafting_scaffold,
        category="drafting",
        write=False,
        input_schema={"type": "object", "properties": {"instruction": {"type": "string"}, "document_type": {"type": "string"}, "matter_id": {"type": "string"}, "jurisdiction": {"type": "string"}}, "required": ["instruction"]},
    ))
