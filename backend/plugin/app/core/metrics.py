from __future__ import annotations

from prometheus_client import Counter, Histogram

AGENT_RUNS = Counter(
    "legal_agent_runs_total",
    "Total agent runs",
    ["agent_type", "status"],
)
AGENT_STEPS = Histogram(
    "legal_agent_steps",
    "Agent steps per run",
    ["agent_type"],
)
AGENT_TOKENS = Counter(
    "legal_agent_tokens_total",
    "Total tokens used by agents",
    ["agent_type", "model"],
)
HTTP_REQUESTS = Counter(
    "legal_http_requests_total",
    "HTTP requests",
    ["method", "path", "status"],
)
