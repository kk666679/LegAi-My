"""OpenTelemetry tracing configuration for the legal AI platform."""
from __future__ import annotations

import uuid
from contextvars import ContextVar

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger(__name__)
settings = get_settings()

# Context variable for correlation ID
correlation_id_var: ContextVar[str] = ContextVar("correlation_id", default="")
request_id_var: ContextVar[str] = ContextVar("request_id", default="")
run_id_var: ContextVar[str] = ContextVar("run_id", default="")


def get_correlation_id() -> str:
    cid = correlation_id_var.get()
    if not cid:
        cid = str(uuid.uuid4())
        correlation_id_var.set(cid)
    return cid


def set_correlation_id(cid: str) -> None:
    correlation_id_var.set(cid)


def get_request_id() -> str:
    rid = request_id_var.get()
    if not rid:
        rid = str(uuid.uuid4())
        request_id_var.set(rid)
    return rid


def set_request_id(rid: str) -> None:
    request_id_var.set(rid)


def get_run_id() -> str:
    return run_id_var.get()


def set_run_id(rid: str) -> None:
    run_id_var.set(rid)


def configure_tracing() -> None:
    """Configure OpenTelemetry tracing if available."""
    try:
        from opentelemetry import trace  # type: ignore[reportMissingImports]
        from opentelemetry.sdk.resources import Resource  # type: ignore[reportMissingImports]
        from opentelemetry.sdk.trace import TracerProvider  # type: ignore[reportMissingImports]
        from opentelemetry.sdk.trace.export import (  # type: ignore[reportMissingImports]
            BatchSpanProcessor,
            ConsoleSpanExporter,
        )

        resource = Resource.create({"service.name": "legal-agents-api", "service.version": "0.1.0"})
        provider = TracerProvider(resource=resource)

        # Console exporter for development (skip in test mode)
        if settings.app_env == "development" and "pytest" not in __import__("sys").modules:
            try:
                provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
            except Exception:
                pass

        # OTLP exporter for production
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import (  # type: ignore[reportMissingImports]
                OTLPSpanExporter,
            )
            otlp_exporter = OTLPSpanExporter(endpoint="http://localhost:4317", insecure=True)
            provider.add_span_processor(BatchSpanProcessor(otlp_exporter))
        except Exception:
            pass

        trace.set_tracer_provider(provider)
        log.info("tracing_configured", backend="opentelemetry")
    except ImportError:
        log.warning("opentelemetry_not_available", msg="Tracing disabled")
    except Exception as e:
        log.warning("tracing_config_failed", error=str(e))


def get_tracer(name: str = "legal-agents"):
    """Get an OpenTelemetry tracer."""
    try:
        from opentelemetry import trace  # type: ignore[reportMissingImports]

        return trace.get_tracer(name)
    except ImportError:
        return None


class TracingMiddleware:
    """ASGI middleware for request tracing and correlation IDs."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return

        import uuid
        rid = str(uuid.uuid4())
        set_request_id(rid)
        set_correlation_id(rid)

        # Add trace headers to response
        async def send_with_trace(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.append((b"x-request-id", rid.encode()))
                headers.append((b"x-correlation-id", rid.encode()))
                message["headers"] = headers
            await send(message)

        await self.app(scope, receive, send_with_trace)
