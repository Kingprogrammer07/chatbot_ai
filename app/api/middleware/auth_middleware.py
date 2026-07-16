"""JWT bearer auth dependency. Re-exports auth_dep for routers."""
from __future__ import annotations

from app.api.dependencies import auth_dep

__all__ = ["auth_dep"]
