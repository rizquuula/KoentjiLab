"""Services package for business logic.

This package contains service modules that encapsulate business logic
and data operations, keeping them separate from HTTP concerns.
"""

from services.key_service import (
    create_key,
    get_key,
    list_keys,
    soft_delete_key,
    update_key,
    reset_rate_limit,
)
from services.stats_service import get_dashboard_stats
from services.utils import generate_api_key, mask_key

__all__ = [
    # Key operations
    "create_key",
    "get_key",
    "list_keys",
    "soft_delete_key",
    "update_key",
    "reset_rate_limit",
    # Statistics
    "get_dashboard_stats",
    # Utilities
    "generate_api_key",
    "mask_key",
]
