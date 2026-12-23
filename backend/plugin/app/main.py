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
from app.schemas.document import DocumentOut, DocumentStatusOut
from app.schemas.matter import MatterOut
from app.api.v1.matters import router as matters_router
from app.api.v1.legal import router as legal_router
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

app.include_router(matters_router)
app.include_router(legal_router)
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
    from sqlalchemy import select
    from app.core.security import create_access_token, verify_password
    from app.models.rbac import User

    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))
    if not email or not password:
        raise HTTPException(status_code=400, detail="Email and password required")

    user = (await session.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is not None:
        if not user.is_active:
            raise HTTPException(status_code=403, detail="User is inactive")
        if user.password_hash:
            if not verify_password(password, user.password_hash):
                raise HTTPException(status_code=401, detail="Invalid credentials")
        elif settings.app_env != "development":
            raise HTTPException(status_code=401, detail="Invalid credentials")
        token = create_access_token(
            subject=str(user.id),
            settings=settings,
            extra={"role": user.role, "email": user.email, "name": user.full_name},
        )
        return {"access_token": token, "token_type": "bearer", "user": {"id": str(user.id), "email": user.email, "name": user.full_name, "role": user.role}}

    # Development-only fallback for local bootstrap; never in production.
    if settings.app_env == "development" and settings.allow_dev_login:
        token = create_access_token(subject=email, settings=settings, extra={"role": "lawyer", "email": email})
        return {"access_token": token, "token_type": "bearer", "user": {"id": email, "email": email, "role": "lawyer", "dev_fallback": True}}

    raise HTTPException(status_code=401, detail="Invalid credentials")


@app.get("/v1/auth/me")
async def get_current_user_info(user: dict = Depends(current_user), session: AsyncSession = Depends(get_db)):
    # Enrich token claims with DB user profile when available.
    from sqlalchemy import select
    from app.models.rbac import User

    user_id = str(user.get("id") or "")
    try:
        uid = uuid.UUID(user_id)
    except (ValueError, TypeError):
        uid = None

    if uid is not None:
        db_user = (await session.execute(select(User).where(User.id == uid))).scalar_one_or_none()
        if db_user is not None:
            return {
                "id": str(db_user.id),
                "email": db_user.email,
                "name": db_user.full_name,
                "role": db_user.role,
                "is_active": db_user.is_active,
            }
    # Dev/fallback token subject may be email.
    return {
        "id": user_id,
        "email": user.get("email") or (user_id if "@" in user_id else None),
        "name": user.get("claims", {}).get("name") if isinstance(user.get("claims"), dict) else None,
        "role": user.get("role", "user"),
    }


@app.get("/v1/matters/{matter_id}/documents")
async def list_documents(
    matter_id: uuid.UUID,
    user: dict = Depends(require_matter_access),
    session: AsyncSession = Depends(get_db),
):
    docs = await DocumentService.list_by_matter(session, matter_id)
    return {"documents": docs, "count": len(docs), "total": len(docs), "nextCursor": None, "hasMore": False}


@app.get("/v1/matters/{matter_id}/documents/{doc_id}", response_model_exclude_none=True)
async def get_document(
    matter_id: uuid.UUID,
    doc_id: uuid.UUID,
    user: dict = Depends(require_matter_access),
    session: AsyncSession = Depends(get_db),
):
    doc = await DocumentService.get(session, doc_id)
    if not doc or doc.matter_id != matter_id:
        raise HTTPException(status_code=404, detail="Document not found")
    status_obj = await DocumentService.get_ingestion_status(session, matter_id=matter_id, doc_id=doc_id)
    payload = DocumentOut.model_validate(doc).model_dump()
    if status_obj:
        payload.update({k: v for k, v in status_obj.items() if k in {"status", "progress", "error", "chunk_count", "has_embeddings"}})
    payload.pop("storage_uri", None)
    return payload


@app.get("/v1/matters/{matter_id}/approvals")
async def list_matter_approvals(
    matter_id: uuid.UUID,
    user: dict = Depends(require_matter_access),
    session: AsyncSession = Depends(get_db),
):
    approvals = await ApprovalService.list_pending(session, matter_id)
    return {"approvals": [ApprovalService.serialize(a) for a in approvals], "count": len(approvals)}


@app.get("/v1/approvals")
async def list_approvals(
    status: str | None = None,
    matterId: uuid.UUID | None = None,
    agentName: str | None = None,
    limit: int = 20,
    cursor: str | None = None,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    offset = int(cursor) if cursor and cursor.isdigit() else 0
    safe_limit = max(1, min(limit, 100))
    actions, total = await ApprovalService.list_approvals(
        session,
        user=user,
        status=status,
        matter_id=matterId,
        agent_name=agentName,
        limit=safe_limit,
        offset=offset,
    )
    next_offset = offset + safe_limit
    return {
        "actions": actions,
        "count": total,
        "nextCursor": str(next_offset) if next_offset < total else None,
        "hasMore": next_offset < total,
    }


@app.get("/v1/approvals/stats")
async def approvals_stats(
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    return await ApprovalService.stats(session, user=user)


@app.get("/v1/approvals/{approval_id}")
async def get_approval(
    approval_id: uuid.UUID,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    approval = await ApprovalService.get_for_user(session, approval_id, user=user)
    if approval is None:
        raise HTTPException(status_code=404, detail="Approval not found")
    return approval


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
    updated = await ApprovalService.approve(session, approval_id, str(user.get("id")), body.get("notes"))
    return ApprovalService.serialize(updated)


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
    updated = await ApprovalService.reject(session, approval_id, str(user.get("id")), body.get("notes") or body.get("reason"))
    return ApprovalService.serialize(updated)


@app.get("/v1/matters/{matter_id}/audit")
async def list_audit_events(
    matter_id: uuid.UUID,
    user: dict = Depends(require_matter_access),
    session: AsyncSession = Depends(get_db),
):
    events = await get_audit_events(session, matter_id)
    return {"events": events, "count": len(events)}


@app.post("/v1/matters/{matter_id}/documents", response_model=DocumentOut, status_code=202, response_model_exclude_none=True)
async def upload_document(
    matter_id: uuid.UUID,
    file: UploadFile,
    jurisdiction: str | None = None,
    language: str | None = None,
    doc_type: str | None = None,
    user: dict = Depends(require_matter_write),
    session: AsyncSession = Depends(get_db),
):
    try:
        rec = await DocumentService.ingest(
            session,
            user,
            matter_id,
            file,
            doc_type=doc_type,
            jurisdiction=jurisdiction,
            language=language,
        )
    except Exception as exc:
        from app.services.documents import DocumentIngestionError
        if isinstance(exc, DocumentIngestionError):
            raise HTTPException(status_code=400, detail=str(exc))
        raise
    status_obj = await DocumentService.get_ingestion_status(session, matter_id=matter_id, doc_id=rec.id)
    payload = DocumentOut.model_validate(rec).model_dump()
    if status_obj:
        payload.update({k: v for k, v in status_obj.items() if k in {"status", "progress", "error", "chunk_count", "has_embeddings"}})
    payload.pop("storage_uri", None)
    return payload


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
    return {"ok": True, "deleted": str(doc_id), "id": str(doc_id), "matterId": str(matter_id)}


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


@app.get("/v1/documents")
async def list_documents_global(
    limit: int = 50,
    offset: int = 0,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    """List documents across matters the user can access (matter-scoped authorization)."""
    from sqlalchemy import select
    from app.models.document import DocumentRecord
    from app.services.matters import MatterService

    visible = await MatterService._visible_matter_ids(session, user)
    if visible == []:
        return {"documents": [], "count": 0, "total": 0, "nextCursor": None, "hasMore": False}
    stmt = select(DocumentRecord)
    if visible is not None:
        stmt = stmt.where(DocumentRecord.matter_id.in_(visible))
    stmt = stmt.order_by(DocumentRecord.created_at.desc()).limit(max(1, min(limit, 100))).offset(max(0, offset))
    rows = list((await session.execute(stmt)).scalars().all())
    items = []
    for rec in rows:
        try:
            status_obj = await DocumentService.get_ingestion_status(session, matter_id=rec.matter_id, doc_id=rec.id, persist=False)
        except Exception:
            status_obj = None
        items.append({
            "id": str(rec.id),
            "matter_id": str(rec.matter_id),
            "matterId": str(rec.matter_id),
            "filename": rec.filename,
            "title": rec.filename,
            "doc_type": rec.doc_type,
            "docType": rec.doc_type,
            "content_type": rec.content_type,
            "status": (status_obj or {}).get("status", (rec.meta or {}).get("status", "uploaded")),
            "progress": (status_obj or {}).get("progress", 0),
            "error": (status_obj or {}).get("error"),
            "chunk_count": (status_obj or {}).get("chunk_count", 0),
            "has_embeddings": (status_obj or {}).get("has_embeddings", False),
            "created_at": rec.created_at.isoformat() if rec.created_at else None,
            "updated_at": rec.created_at.isoformat() if rec.created_at else None,
            "createdAt": rec.created_at.isoformat() if rec.created_at else None,
            "updatedAt": rec.created_at.isoformat() if rec.created_at else None,
            "version": 1,
        })
    return {"documents": items, "count": len(items), "total": len(items), "nextCursor": None, "hasMore": False}


@app.get("/v1/documents/stats")
async def documents_stats_global(
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    """Aggregate document stats across matters the user can access."""
    from sqlalchemy import select
    from app.models.document import DocumentRecord
    from app.services.matters import MatterService

    visible = await MatterService._visible_matter_ids(session, user)
    if visible == []:
        return {"total": 0, "byStatus": {}, "by_status": {}}
    stmt = select(DocumentRecord)
    if visible is not None:
        stmt = stmt.where(DocumentRecord.matter_id.in_(visible))
    rows = list((await session.execute(stmt)).scalars().all())
    by_status: dict[str, int] = {}
    for rec in rows:
        status = str((rec.meta or {}).get("status") or "uploaded")
        by_status[status] = by_status.get(status, 0) + 1
    return {"total": len(rows), "byStatus": by_status, "by_status": by_status}


@app.get("/v1/documents/{doc_id}", response_model_exclude_none=True)
async def get_document_global(
    doc_id: uuid.UUID,
    user: dict = Depends(current_user),
    session: AsyncSession = Depends(get_db),
):
    """Get a document by ID; enforces matter access."""
    doc = await DocumentService.get(session, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    # Enforce matter access.
    from app.core.rbac import check_matter_access
    allowed = await check_matter_access(session, str(user.get("id")), doc.matter_id)
    if not allowed:
        raise HTTPException(status_code=403, detail="No access to this matter")
    status_obj = await DocumentService.get_ingestion_status(session, matter_id=doc.matter_id, doc_id=doc_id)
    payload = DocumentOut.model_validate(doc).model_dump()
    if status_obj:
        payload.update({k: v for k, v in status_obj.items() if k in {"status", "progress", "error", "chunk_count", "has_embeddings"}})
    payload.pop("storage_uri", None)
    return payload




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
