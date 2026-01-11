"""Application constants and magic values.

This module centralizes all magic numbers, strings, and configuration defaults
to make them easier to maintain and modify.
"""

from typing import Final

# =============================================================================
# API Key Generation
# =============================================================================
API_KEY_PREFIX: Final[str] = "klab"
API_KEY_TOKEN_LENGTH: Final[int] = 32  # Results in ~43 characters base64

# =============================================================================
# Rate Limiting
# =============================================================================
DEFAULT_RATE_LIMIT_DAILY: Final[int] = 6000

# Rate limit usage buckets for statistics
RATE_LIMIT_BUCKETS: Final[tuple[str, ...]] = (
    "0-25%",
    "25-50%",
    "50-75%",
    "75-100%",
)

# =============================================================================
# Pagination
# =============================================================================
DEFAULT_PAGE_SIZE: Final[int] = 20
MIN_PAGE_NUMBER: Final[int] = 1

# =============================================================================
# Date Ranges
# =============================================================================
DATE_RANGE_7_DAYS: Final[str] = "7d"
DATE_RANGE_30_DAYS: Final[str] = "30d"
DATE_RANGE_90_DAYS: Final[str] = "90d"
DATE_RANGE_CUSTOM: Final[str] = "custom"
DEFAULT_TREND_DAYS: Final[int] = 30

# Date range mapping (days)
DATE_RANGE_DAYS: Final[dict[str, int]] = {
    DATE_RANGE_7_DAYS: 7,
    DATE_RANGE_30_DAYS: 30,
    DATE_RANGE_90_DAYS: 90,
}

# =============================================================================
# Key Status Filters
# =============================================================================
STATUS_ACTIVE: Final[str] = "active"
STATUS_EXPIRED: Final[str] = "expired"
STATUS_DELETED: Final[str] = "deleted"

# =============================================================================
# Session Configuration
# =============================================================================
SESSION_SALT: Final[str] = "session"
SESSION_MAX_AGE_SECONDS: Final[int] = 86400  # 24 hours

# =============================================================================
# HTTP Headers
# =============================================================================
HTMX_REQUEST_HEADER: Final[str] = "HX-Request"
HTMX_TRIGGER_HEADER: Final[str] = "HX-Trigger"

# =============================================================================
# Database Configuration
# =============================================================================
DB_POOL_SIZE: Final[int] = 10
DB_MAX_OVERFLOW: Final[int] = 20

# =============================================================================
# Subscription Types
# =============================================================================
SUBSCRIPTION_NONE_LABEL: Final[str] = "None"
