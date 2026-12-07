from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.core.logging import get_logger
from app.mcp.config import MCPSettings

log = get_logger(__name__)


@dataclass
class MCPLifecycle:
    settings: MCPSettings
    started: bool = False
    resources: dict[str, Any] = field(default_factory=dict)

    async def startup(self) -> None:
        if self.started:
            return
        self.started = True
        log.info("mcp_startup", server=self.settings.server_name, version=self.settings.server_version)

    async def shutdown(self) -> None:
        if not self.started:
            return
        self.resources.clear()
        self.started = False
        log.info("mcp_shutdown", server=self.settings.server_name)
