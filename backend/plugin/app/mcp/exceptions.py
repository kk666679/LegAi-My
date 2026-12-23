from __future__ import annotations

from typing import Any


class MCPError(RuntimeError):
    """Base MCP error."""

    code = "mcp_error"

    def __init__(self, message: str, *, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {"error": self.code, "message": self.message, "details": self.details}


class MCPNotFoundError(MCPError, KeyError):
    code = "not_found"


class MCPValidationError(MCPError, ValueError):
    code = "validation_error"


class MCPAuthenticationError(MCPError):
    code = "authentication_required"


class MCPAuthorizationError(MCPError):
    code = "forbidden"


class MCPRateLimitError(MCPError):
    code = "rate_limited"


class MCPExecutionError(MCPError):
    code = "execution_error"


class MCPUnavailableError(MCPError):
    code = "unavailable"


class UnverifiedAnswerError(MCPError):
    """Raised when an answer cannot be grounded in verified citations."""

    code = "unverified_answer"
