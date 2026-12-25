from __future__ import annotations

# Re-export from RBAC module to avoid duplicate table definitions
from app.models.rbac import Client, Matter, MatterMember, Organization

__all__ = ["Client", "Matter", "MatterMember", "Organization"]
