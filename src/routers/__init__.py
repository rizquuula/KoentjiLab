"""Routers package for FastAPI route handlers.

This package contains all route handlers organized by feature area.
"""

from routers.auth import router as auth_router
from routers.dashboard import router as dashboard_router
from routers.keys import router as keys_router

__all__ = [
    "auth_router",
    "dashboard_router",
    "keys_router",
]
