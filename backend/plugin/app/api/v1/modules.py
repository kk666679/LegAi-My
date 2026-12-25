from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.security import current_user

router = APIRouter(prefix="/v1", tags=["dashboard-modules"])


def _empty_collection(name: str) -> dict:
    return {name: [], "items": [], "total": 0}


@router.get("/agents")
async def agents(user: dict = Depends(current_user)):
    return _empty_collection("agents")


@router.get("/agents/analytics")
async def agents_analytics(user: dict = Depends(current_user)):
    return {"runs": 0, "completed": 0, "failed": 0, "pending": 0, "budget": {}, "metrics": []}


@router.get("/agents/{agent_id}")
async def agent_detail(agent_id: str, user: dict = Depends(current_user)):
    return {"id": agent_id, "name": agent_id, "status": "available", "runs": [], "metrics": {}}


@router.get("/agents/{agent_id}/runs")
async def agent_runs(agent_id: str, user: dict = Depends(current_user)):
    return {"agentId": agent_id, "runs": [], "total": 0}


@router.get("/research")
async def research(user: dict = Depends(current_user)):
    return _empty_collection("sessions")


@router.get("/research/sessions")
async def research_sessions(user: dict = Depends(current_user)):
    return _empty_collection("sessions")


@router.get("/research/sessions/{session_id}")
async def research_session(session_id: str, user: dict = Depends(current_user)):
    return {"id": session_id, "status": "draft", "findings": [], "citations": [], "timeline": []}


@router.get("/research/analytics")
async def research_analytics(user: dict = Depends(current_user)):
    return {"sessions": 0, "queries": 0, "citations": 0, "metrics": []}


@router.get("/automations")
async def automations(user: dict = Depends(current_user)):
    return _empty_collection("automations")


@router.get("/automations/{automation_id}")
async def automation_detail(automation_id: str, user: dict = Depends(current_user)):
    return {"id": automation_id, "status": "draft", "runs": [], "versions": []}


@router.get("/analysis")
async def analysis(user: dict = Depends(current_user)):
    return {"findings": [], "risks": [], "obligations": [], "summary": "Insufficient verified evidence."}


@router.get("/assistant")
async def assistant(user: dict = Depends(current_user)):
    return {"threads": [], "suggestions": [], "status": "ready"}


@router.get("/risk")
async def risk(user: dict = Depends(current_user)):
    return {"scores": [], "alerts": [], "summary": "Insufficient verified evidence."}


@router.get("/saved")
async def saved(user: dict = Depends(current_user)):
    return _empty_collection("items")


@router.get("/search")
async def search(query: str | None = None, user: dict = Depends(current_user)):
    return {"query": query or "", "results": [], "total": 0}


@router.get("/settings")
async def settings(user: dict = Depends(current_user)):
    return {"profile": {}, "appearance": {}, "notifications": {}, "security": {}, "integrations": [], "ai": {}}
