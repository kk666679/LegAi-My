from __future__ import annotations

import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse
from prometheus_client import make_asgi_app
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import get_available_agent_types
from app.core.config import get_settings
from app.core.db import engine, get_db
from app.core.logging import configure_logging, get_logger
from app.core.rbac import require_matter_access, require_matter_write
from app.core.security import current_user
from app.core.tracing import TracingMiddleware, configure_tracing
from app.mcp.server import lifecycle as mcp_lifecycle
from app.mcp.server import mcp
from app.schemas.agent import AgentRunAccepted, AgentRunOut, AgentRunRequest
from app.schemas.document import DocumentOut
from app.schemas.matter import MatterCreate, MatterOut
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse
from app.services.agents import AgentService
from app.services.approvals import ApprovalService
from app.services.audit import get_audit_events
from app.services.documents import DocumentService
from app.services.matters import MatterService
from app.services.rag import RAGService
from app.services.retrieval import RetrievalService
from app.workers.tasks import execute_agent_run

settings = get_settings()
configure_logging(settings.log_level)
configure_tracing()
log = get_logger(__name__)

# Load all skills at startup
get_available_agent_types()


@asynccontextmanager
async def lifespan(_: FastAPI):
    log.info("startup", env=settings.app_env, retrieval_backend=settings.retrieval_backend)
    await mcp_lifecycle.startup()
    try:
        yield
    finally:
        await mcp_lifecycle.shutdown()
        await engine.dispose()


app = FastAPI(
    title="Legal Autonomous Agents API",
    version="0.1.0",
    default_response_class=ORJSONResponse,
    lifespan=lifespan,
)
app.add_middleware(TracingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
if settings.metrics_enabled:
    app.mount("/metrics", make_asgi_app())

# Mount FastMCP 4 server as ASGI app at /mcp
app.mount("/mcp", mcp.http_app())


@app.get("/health/providers")
async def health_providers():
    from app.services.provider_probe import probe_runtime_providers
    return await probe_runtime_providers(settings)


@app.get("/health/tokenizers")
async def health_tokenizers():
    from app.llm.tokenizer import tokenizer_status
    models = [settings.small_model_name, settings.large_model_name]
    return {"ok": True, "models": [tokenizer_status(m) for m in models]}


@app.get("/health")
async def health():
    from app.services.provider_probe import probe_runtime_providers

    providers = await probe_runtime_providers(settings)
    capabilities = {
        "database": providers["database"]["ok"],
        "retrieval": settings.retrieval_backend == "pg",
        "llm": providers["tgi"]["ok"] or providers["ollama"]["chat_ok"],
        "embeddings": providers["ollama"]["embeddings_ok"],
        "ollama_reachable": providers["ollama"]["reachable"],
    }
    overall = capabilities["database"] and capabilities["retrieval"]
    return {
        "ok": overall,
        "retrieval_backend": settings.retrieval_backend,
        "draft_only": True,
        "capabilities": capabilities,
        "providers": providers,
    }


@app.post("/v1/auth/login")
async def login(body: dict, session: AsyncSession = Depends(get_db)):
    """Authenticate user and return JWT token."""
    from app.core.security import create_access_token
    email = body.get("email", "")
    password = body.get("password", "")
    # In production, verify against users table
    # For now, accept dev login
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password required")
    token = create_access_token(subject=email, settings=settings, extra={"role": "lawyer"})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/v1/auth/me")
async def get_current_user_info(user: dict = Depends(current_user)):
    return user


@app.get("/v1/matters", response_model=list[MatterOut])
async def list_matters(
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.list_by_user(session, user)


@app.get("/v1/matters/{matter_id}/documents")
async def list_documents(
    matter_id: uuid.UUID,
    user: dict = Depends(require_matter_access),
    session: AsyncSession = Depends(get_db),
):
    docs = await DocumentService.list_by_matter(session, matter_id)
    return {"documents": docs, "count": len(docs)}


@app.get("/v1/matters/{matter_id}/documents/{doc_id}")
async def get_document(
    matter_id: uuid.UUID,
    doc_id: uuid.UUID,
    user: dict = Depends(require_matter_access),
    session: AsyncSession = Depends(get_db),
):
    doc = await DocumentService.get(session, doc_id)
    if not doc or doc.matter_id != matter_id:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@app.get("/v1/matters/{matter_id}/approvals")
async def list_approvals(
    matter_id: uuid.UUID,
    user: dict = Depends(require_matter_access),
    session: AsyncSession = Depends(get_db),
):
    approvals = await ApprovalService.list_pending(session, matter_id)
    return {"approvals": approvals, "count": len(approvals)}


@app.post("/v1/approvals/{approval_id}/approve")
async def approve_action(
    approval_id: uuid.UUID,
    body: dict,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    approval = await ApprovalService.get_approval(session, approval_id)
    if approval is None:
        raise HTTPException(status_code=404, detail="Approval not found")
    await require_matter_write(approval.matter_id, user, session)
    approval = await ApprovalService.approve(session, approval_id, str(user.get("id")), body.get("notes"))
    return approval


@app.post("/v1/approvals/{approval_id}/reject")
async def reject_action(
    approval_id: uuid.UUID,
    body: dict,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    approval = await ApprovalService.get_approval(session, approval_id)
    if approval is None:
        raise HTTPException(status_code=404, detail="Approval not found")
    await require_matter_write(approval.matter_id, user, session)
    approval = await ApprovalService.reject(session, approval_id, str(user.get("id")), body.get("notes"))
    return approval


@app.get("/v1/matters/{matter_id}/audit")
async def list_audit_events(
    matter_id: uuid.UUID,
    user: dict = Depends(require_matter_access),
    session: AsyncSession = Depends(get_db),
):
    events = await get_audit_events(session, matter_id)
    return {"events": events, "count": len(events)}


@app.post("/v1/matters", response_model=MatterOut, status_code=201)
async def create_matter(
    body: MatterCreate,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MatterService.create(session, user, body)


@app.post("/v1/matters/{matter_id}/documents", response_model=DocumentOut, status_code=202)
async def upload_document(
    matter_id: uuid.UUID,
    file: UploadFile,
    jurisdiction: str | None = None,
    language: str | None = None,
    doc_type: str | None = None,
    user: dict = Depends(require_matter_write),
    session: AsyncSession = Depends(get_db),
):
    return await DocumentService.ingest(
        session,
        user,
        matter_id,
        file,
        doc_type=doc_type,
        jurisdiction=jurisdiction,
        language=language,
    )


@app.delete("/v1/matters/{matter_id}/documents/{doc_id}")
async def delete_document(
    matter_id: uuid.UUID,
    doc_id: uuid.UUID,
    user: dict = Depends(require_matter_write),
    session: AsyncSession = Depends(get_db),
):
    ok = await DocumentService.delete(session, matter_id=matter_id, doc_id=doc_id, user=user)
    if not ok:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"ok": True, "deleted": str(doc_id)}


@app.get("/v1/matters/{matter_id}/documents/{doc_id}/status")
async def get_document_status(
    matter_id: uuid.UUID,
    doc_id: uuid.UUID,
    user: dict = Depends(require_matter_access),
    session: AsyncSession = Depends(get_db),
):
    status_obj = await DocumentService.get_ingestion_status(session, matter_id=matter_id, doc_id=doc_id)
    if status_obj is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return status_obj


@app.post("/v1/matters/{matter_id}/agents/{agent_type}/run", response_model=AgentRunAccepted, status_code=202)
async def run_agent(
    matter_id: uuid.UUID,
    agent_type: str,
    body: AgentRunRequest,
    user: dict = Depends(require_matter_write),
    session: AsyncSession = Depends(get_db),
):
    from app.core.metrics import AGENT_RUNS

    allowed = set(get_available_agent_types())
    if agent_type not in allowed:
        AGENT_RUNS.labels(agent_type=agent_type, status="rejected").inc()
        raise HTTPException(status_code=400, detail=f"Unknown agent type. Allowed: {sorted(allowed)}")
    run = await AgentService.create_run(session, matter_id=matter_id, agent_type=agent_type, goal=body.goal, user=user)
    task = execute_agent_run.delay(str(run.id))
    AGENT_RUNS.labels(agent_type=run.agent_type, status="queued").inc()
    return AgentRunAccepted(task_id=task.id, run_id=run.id, status="queued")


@app.get("/v1/agent-runs/{run_id}", response_model=AgentRunOut)
async def get_agent_run(
    run_id: uuid.UUID,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    run = await AgentService.get_run(session, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    await require_matter_access(run.matter_id, user, session)
    return run


@app.post("/v1/matters/{matter_id}/search")
async def search_documents(
    matter_id: uuid.UUID,
    body: dict,
    user: dict = Depends(require_matter_access),
    session: AsyncSession = Depends(get_db),
):
    _ = user
    query = str(body.get("query", ""))
    jurisdiction = body.get("jurisdiction")
    language = body.get("language")
    limit = int(body.get("limit", 10))
    service = RetrievalService(session)
    results = await service.hybrid_search(
        query=query,
        matter_id=str(matter_id),
        jurisdiction=jurisdiction,
        language=language,
        limit=limit,
    )
    return {"results": results, "count": len(results)}


@app.post("/v1/matters/{matter_id}/rag/query", response_model=RAGQueryResponse)
async def rag_query(
    matter_id: uuid.UUID,
    body: RAGQueryRequest,
    user: dict = Depends(require_matter_access),
    session: AsyncSession = Depends(get_db),
):
    _ = user
    service = RAGService(session)
    result = await service.query(
        matter_id=str(matter_id),
        query=body.query,
        top_k=body.top_k,
        jurisdiction=body.jurisdiction,
        language=body.language,
        verified_only=body.verified_only,
        include_context=body.include_context,
    )
    return RAGQueryResponse(**result)


def run() -> None:
    import uvicorn

    uvicorn.run("app.main:app", host=settings.api_host, port=settings.api_port, reload=settings.app_debug)
