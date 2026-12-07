from __future__ import annotations

import time
from collections import defaultdict, deque

from app.mcp.exceptions import MCPRateLimitError


class RateLimitMiddleware:
    """Simple in-memory per-actor/per-tool rate limiter."""

    def __init__(self, limit_per_minute: int = 120):
        self.limit_per_minute = max(1, int(limit_per_minute))
        self._events: dict[str, deque[float]] = defaultdict(deque)

    async def check(self, *, actor_id: str | None, tool: str) -> None:
        key = f"{actor_id or 'anonymous'}:{tool}"
        now = time.monotonic()
        window_start = now - 60.0
        q = self._events[key]
        while q and q[0] < window_start:
            q.popleft()
        if len(q) >= self.limit_per_minute:
            raise MCPRateLimitError("Rate limit exceeded", details={"tool": tool, "actor_id": actor_id, "limit_per_minute": self.limit_per_minute})
        q.append(now)
