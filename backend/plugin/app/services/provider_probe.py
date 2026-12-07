from __future__ import annotations

import asyncio
from typing import Any

import httpx
from sqlalchemy import text

from app.core.config import Settings
from app.core.db import get_sessionmaker


async def _probe_db() -> dict[str, Any]:
    try:
        sm = get_sessionmaker()
        async with sm() as session:
            await session.execute(text("SELECT 1"))
        return {"ok": True}
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:300]}


async def _probe_tgi(base_url: str, api_key: str | None) -> dict[str, Any]:
    base = (base_url or "").rstrip("/")
    if not base:
        return {"ok": False, "configured": False, "base_url": base}
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    try:
        async with httpx.AsyncClient(timeout=8.0, headers=headers, follow_redirects=True) as client:
            last_status = None
            for path in ["/models", "/health"]:
                r = await client.get(f"{base}{path}")
                last_status = r.status_code
                if r.status_code < 400:
                    return {"ok": True, "configured": True, "base_url": base, "status_code": r.status_code, "path": path}
            return {"ok": False, "configured": True, "base_url": base, "status_code": last_status}
    except Exception as exc:
        return {"ok": False, "configured": True, "base_url": base, "error": str(exc)[:300]}


async def _probe_ollama(host: str, api_key: str | None, embedding_model: str) -> dict[str, Any]:
    base = (host or "").rstrip("/")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    out: dict[str, Any] = {
        "ok": False,
        "reachable": False,
        "chat_ok": False,
        "embeddings_ok": False,
        "base_url": base,
        "has_api_key": bool(api_key),
    }
    if not base:
        return out
    try:
        async with httpx.AsyncClient(timeout=15.0, headers=headers, follow_redirects=True) as client:
            try:
                tags = await client.get(f"{base}/api/tags")
                out["tags_status"] = tags.status_code
                out["reachable"] = tags.status_code < 500
            except Exception as exc:
                out["error"] = str(exc)[:300]
                out["reachable"] = False

            # Embeddings probe: only meaningful when reachable; 401 means key/host lacks embedding access.
            for path, payload in [
                ("/api/embed", {"model": embedding_model, "input": "healthcheck"}),
                ("/api/embeddings", {"model": embedding_model, "prompt": "healthcheck"}),
            ]:
                try:
                    er = await client.post(f"{base}{path}", json=payload)
                    if er.status_code < 400:
                        data = er.json()
                        emb = data.get("embeddings") or data.get("embedding")
                        dim = len(emb[0]) if isinstance(emb, list) and emb and isinstance(emb[0], list) else (len(emb) if isinstance(emb, list) else None)
                        out["embeddings_ok"] = True
                        out["embeddings_path"] = path
                        out["embedding_dimensions"] = dim
                        break
                    out["embeddings_status"] = er.status_code
                    if er.status_code in {401, 403}:
                        out["embeddings_error"] = "unauthorized"
                except Exception as exc:
                    out["embeddings_error"] = str(exc)[:200]

            # Chat probe only when reachable and authorized for tags/chat.
            if out["reachable"]:
                try:
                    cr = await client.post(
                        f"{base}/api/chat",
                        json={"model": embedding_model, "messages": [{"role": "user", "content": "Reply with OK"}], "stream": False},
                    )
                    out["chat_status"] = cr.status_code
                    out["chat_ok"] = cr.status_code < 400
                    if cr.status_code in {401, 403}:
                        out["chat_error"] = "unauthorized"
                except Exception as exc:
                    out["chat_error"] = str(exc)[:200]
    except Exception as exc:
        out["error"] = str(exc)[:300]
        return out
    out["ok"] = out["reachable"] and (out["embeddings_ok"] or out["chat_ok"])
    return out


async def probe_runtime_providers(settings: Settings) -> dict[str, Any]:
    db_task = _probe_db()
    tgi_small_task = _probe_tgi(settings.tgi_small_url, settings.tgi_api_key or settings.ollama_api_key)
    tgi_large_task = _probe_tgi(settings.tgi_large_url, settings.tgi_api_key or settings.ollama_api_key)
    ollama_task = _probe_ollama(settings.ollama_host, settings.ollama_api_key, settings.embedding_model)
    db, tgi_small, tgi_large, ollama = await asyncio.gather(db_task, tgi_small_task, tgi_large_task, ollama_task)
    return {
        "database": db,
        "tgi": {
            "ok": bool(tgi_small.get("ok") or tgi_large.get("ok")),
            "small": tgi_small,
            "large": tgi_large,
        },
        "ollama": ollama,
    }
