from __future__ import annotations

from dataclasses import dataclass, field

from app.core.config import get_settings


@dataclass(frozen=True)
class MCPSettings:
    """Runtime settings for the MCP server layer."""

    server_name: str = "Legai-My-MCP"
    server_version: str = "2.0.0"
    default_timeout_s: float = 30.0
    max_timeout_s: float = 120.0
    require_auth: bool = False
    audit_enabled: bool = True
    rate_limit_per_minute: int = 120
    default_jurisdiction: str = "MY"
    default_language: str = "en"
    allowed_categories: tuple[str, ...] = (
        "kb",
        "research",
        "drafting",
        "regulatory",
        "compliance",
        "agents",
        "governance",
    )
    metadata: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_app_settings(cls) -> MCPSettings:
        s = get_settings()
        return cls(
            require_auth=s.app_env != "development",
            default_jurisdiction=getattr(s, "app_default_jurisdiction", "MY") or "MY",
            metadata={
                "app_env": s.app_env,
                "retrieval_backend": s.retrieval_backend,
            },
        )
