from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.core.logging import get_logger
from app.mcp.config import MCPSettings

log = get_logger(__name__)


def startup_check() -> dict[str, Any]:
    """Fail-fast checks for MCP evidence-chain dependencies.

    Verifies the bundled verified LOM catalog is present/non-empty and that
    source snapshot hashes are available for provenance.
    """
    from app.mcp.kb import load_source_snapshot_hashes, load_verified_catalog

    catalog = load_verified_catalog()
    if not catalog:
        raise RuntimeError("MCP startup check failed: verified LOM catalog is empty or missing")
    if not isinstance(catalog, dict):
        raise RuntimeError("MCP startup check failed: verified LOM catalog must be a dict")

    snapshot_hashes = load_source_snapshot_hashes()
    catalog_hash = (snapshot_hashes.get("lom_principal_acts_catalog.json") or {}).get("sha256")
    if not catalog_hash:
        raise RuntimeError("MCP startup check failed: source snapshot hash for lom_principal_acts_catalog.json is missing")

    # Spot-check required provenance fields exist in records.
    records = list(catalog.values())
    bad = [r for r in records if not isinstance(r, dict)]
    if bad:
        raise RuntimeError("MCP startup check failed: verified catalog contains non-object records")
    missing_snapshot = [r.get("id") for r in records if not ((r.get("systemTimeline") or {}).get("sourceSnapshotId"))]
    if missing_snapshot:
        raise RuntimeError(
            f"MCP startup check failed: {len(missing_snapshot)} catalog records missing systemTimeline.sourceSnapshotId"
        )

    return {
        "ok": True,
        "verified_catalog_records": len(catalog),
        "catalog_snapshot_sha256": catalog_hash,
    }


@dataclass
class MCPLifecycle:
    settings: MCPSettings
    started: bool = False
    resources: dict[str, Any] = field(default_factory=dict)

    async def startup(self) -> None:
        if self.started:
            return
        check = startup_check()
        self.resources["startup_check"] = check
        self.started = True
        log.info("mcp_startup", server=self.settings.server_name, version=self.settings.server_version, **check)

    async def shutdown(self) -> None:
        if not self.started:
            return
        self.resources.clear()
        self.started = False
        log.info("mcp_shutdown", server=self.settings.server_name)
