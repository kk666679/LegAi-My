from __future__ import annotations

import asyncio
import inspect
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text

from app.core.db import get_sessionmaker
from app.core.logging import get_logger
from app.mcp.config import MCPSettings
from app.mcp.exceptions import MCPAuthorizationError, MCPError, MCPExecutionError, MCPNotFoundError, MCPRateLimitError
from app.mcp.middleware.audit import AuditMiddleware
from app.mcp.middleware.authentication import AuthenticationMiddleware
from app.mcp.middleware.authorization import AuthorizationMiddleware
from app.mcp.middleware.rate_limit import RateLimitMiddleware
from app.mcp.middleware.tenant_context import TenantContextMiddleware

log = get_logger(__name__)

ToolFn = Callable[..., Awaitable[dict[str, Any]] | dict[str, Any]]


# Backward-compatible error names used across the repo/tests.
class MCPToolError(RuntimeError):
    """Base MCP tool error."""


class MCPToolNotFoundError(MCPToolError, KeyError):
    pass


class MCPToolNotExecutableError(MCPToolError, RuntimeError):
    pass


class MCPToolExecutionError(MCPToolError):
    pass


@dataclass
class ToolDef:
    name: str
    description: str
    fn: ToolFn | None = None
    write: bool = False
    executable: bool = True
    category: str = "general"
    input_schema: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    requires_matter: bool = False
    matter_write: bool | None = None

    def __post_init__(self) -> None:
        self.name = self.name.strip()
        if not self.name:
            raise ValueError("Tool name cannot be empty")
        if self.fn is None:
            self.executable = False


class MCPToolRegistry:
    """In-process MCP-style tool registry with middleware hooks."""

    def __init__(
        self,
        *,
        default_timeout_s: float = 30.0,
        settings: MCPSettings | None = None,
        authentication: AuthenticationMiddleware | None = None,
        authorization: AuthorizationMiddleware | None = None,
        tenant_context: TenantContextMiddleware | None = None,
        audit: AuditMiddleware | None = None,
        rate_limit: RateLimitMiddleware | None = None,
    ) -> None:
        self.settings = settings or MCPSettings()
        self._tools: dict[str, ToolDef] = {}
        self.default_timeout_s = max(0.1, float(default_timeout_s))
        self.authentication = authentication or AuthenticationMiddleware()
        self.authorization = authorization or AuthorizationMiddleware()
        self.tenant_context = tenant_context or TenantContextMiddleware()
        self.audit = audit or AuditMiddleware()
        self.rate_limit = rate_limit or RateLimitMiddleware(self.settings.rate_limit_per_minute)

    def register(self, tool: ToolDef) -> None:
        if not isinstance(tool, ToolDef):
            raise TypeError("tool must be ToolDef")
        self._tools[tool.name] = tool
        log.debug("mcp_tool_registered", tool=tool.name, write=tool.write, executable=tool.executable, category=tool.category)

    def unregister(self, name: str) -> bool:
        return self._tools.pop(name, None) is not None

    def get(self, name: str) -> ToolDef | None:
        return self._tools.get(name)

    def has(self, name: str) -> bool:
        return name in self._tools

    def names(self) -> list[str]:
        return sorted(self._tools)

    def list_tools(self) -> list[ToolDef]:
        return [self._tools[k] for k in self.names()]

    def describe(self) -> list[dict[str, Any]]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "write": t.write,
                "executable": t.executable,
                "category": t.category,
                "input_schema": t.input_schema,
                "metadata": t.metadata,
            }
            for t in self.list_tools()
        ]

    async def _invoke(self, fn: ToolFn, args: dict[str, Any]) -> dict[str, Any]:
        result = fn(args)
        if inspect.isawaitable(result):
            result = await result
        if not isinstance(result, dict):
            return {"result": result}
        return result

    async def _call_with_optional_matter_auth(
        self, *, tool: ToolDef, auth: Any, tenant: Any, payload: dict[str, Any], timeout: float
    ) -> dict[str, Any]:
        matter_id = tenant.matter_id or payload.get("matter_id")
        requires_matter = tool.requires_matter or matter_id is not None
        if not requires_matter:
            return await asyncio.wait_for(self._invoke(tool.fn, payload), timeout=timeout)  # type: ignore[arg-type]

        matter_write = tool.write if tool.matter_write is None else bool(tool.matter_write)
        sm = get_sessionmaker()
        async with sm() as session:
            # Validate matter access before tool execution; tools that do DB work should
            # also bind app.matter_id in their own transactions.
            await self.authorization.authorize_matter(session=session, auth=auth, matter_id=matter_id, write=matter_write)
            if matter_id:
                async with session.begin():
                    await session.execute(text("SELECT set_config('app.matter_id', :mid, true)"), {"mid": str(matter_id)})
            return await asyncio.wait_for(self._invoke(tool.fn, payload), timeout=timeout)  # type: ignore[arg-type]

    async def call(self, name: str, args: dict[str, Any] | None = None, *, timeout_s: float | None = None) -> dict[str, Any]:
        tool = self._tools.get(name)
        if tool is None:
            raise MCPToolNotFoundError(f"Unknown tool: {name}")
        if not tool.executable or tool.fn is None:
            raise MCPToolNotExecutableError(f"Tool '{name}' has no bound implementation")
        payload = args if isinstance(args, dict) else {}
        timeout = self.default_timeout_s if timeout_s is None else max(0.1, float(timeout_s))
        timeout = min(timeout, self.settings.max_timeout_s)

        auth = await self.authentication.authenticate(payload)
        tenant = await self.tenant_context.resolve(payload)
        try:
            await self.rate_limit.check(actor_id=auth.actor_id, tool=name)
            await self.authorization.authorize(auth=auth, tool_name=name, write=tool.write, category=tool.category)
        except (MCPAuthorizationError, MCPRateLimitError) as exc:
            await self.audit.emit(tool=name, ok=False, actor_id=auth.actor_id, matter_id=tenant.matter_id, details={"error": exc.code})
            raise

        log.info("mcp_tool_call", tool=name, write=tool.write, category=tool.category, actor_id=auth.actor_id, matter_id=tenant.matter_id)
        try:
            result = await self._call_with_optional_matter_auth(tool=tool, auth=auth, tenant=tenant, payload=payload, timeout=timeout)
        except TimeoutError as exc:
            await self.audit.emit(tool=name, ok=False, actor_id=auth.actor_id, matter_id=tenant.matter_id, details={"error": "timeout"})
            log.warning("mcp_tool_timeout", tool=name, timeout_s=timeout)
            raise MCPToolExecutionError(f"Tool '{name}' timed out after {timeout}s") from exc
        except (MCPToolError, MCPAuthorizationError, MCPRateLimitError):
            await self.audit.emit(tool=name, ok=False, actor_id=auth.actor_id, matter_id=tenant.matter_id, details={"error": "tool_error"})
            raise
        except MCPNotFoundError as exc:
            raise MCPToolNotFoundError(str(exc)) from exc
        except MCPExecutionError as exc:
            await self.audit.emit(tool=name, ok=False, actor_id=auth.actor_id, matter_id=tenant.matter_id, details={"error": "execution_error"})
            raise MCPToolExecutionError(str(exc)) from exc
        except MCPError:
            # Preserve typed MCP errors (e.g. UnverifiedAnswerError) without wrapping.
            await self.audit.emit(tool=name, ok=False, actor_id=auth.actor_id, matter_id=tenant.matter_id, details={"error": "mcp_error"})
            raise
        except Exception as exc:
            await self.audit.emit(tool=name, ok=False, actor_id=auth.actor_id, matter_id=tenant.matter_id, details={"error": "exception"})
            log.exception("mcp_tool_error", tool=name)
            raise MCPToolExecutionError(f"Tool '{name}' failed: {exc}") from exc

        await self.audit.emit(tool=name, ok=True, actor_id=auth.actor_id, matter_id=tenant.matter_id, details={"category": tool.category})
        return result
