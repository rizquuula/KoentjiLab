"""Pydantic schemas for request/response validation.

This module defines Pydantic models for API request/response serialization
and validation, separate from the SQLAlchemy ORM models.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from constants import DEFAULT_RATE_LIMIT_DAILY


# =============================================================================
# Base Schemas
# =============================================================================


class AuthKeyBase(BaseModel):
    """Base schema for authentication key data.

    Contains common fields shared between create and update operations.
    """

    device_id: str = Field(..., min_length=1, max_length=255)
    subscription: Optional[str] = Field(None, max_length=255)
    rate_limit_daily: Optional[int] = Field(DEFAULT_RATE_LIMIT_DAILY, ge=0)
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    expired_at: Optional[datetime] = None


# =============================================================================
# Input Schemas
# =============================================================================


class AuthKeyCreate(AuthKeyBase):
    """Schema for creating a new authentication key.

    Inherits all fields from AuthKeyBase with required device_id.
    """

    pass


class AuthKeyUpdate(BaseModel):
    """Schema for updating an authentication key.

    All fields are optional to allow partial updates.
    """

    device_id: Optional[str] = Field(None, min_length=1, max_length=255)
    subscription: Optional[str] = Field(None, max_length=255)
    rate_limit_daily: Optional[int] = Field(None, ge=0)
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    expired_at: Optional[datetime] = None


# =============================================================================
# Output Schemas
# =============================================================================


class AuthKeyResponse(BaseModel):
    """Full authentication key response with all fields.

    Used when returning complete key details (including the actual key).
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    key: str
    device_id: str
    subscription: Optional[str]
    rate_limit_daily: Optional[int]
    rate_limit_remaining: Optional[int]
    rate_limit_updated_at: Optional[datetime]
    username: Optional[str]
    email: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    expired_at: Optional[datetime]
    deleted_at: Optional[datetime]
    is_active: bool
    is_expired: bool
    rate_limit_percentage: float


class AuthKeyMasked(BaseModel):
    """Authentication key response with masked key for display.

    Used in list views where the full key should not be exposed.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    key_masked: str
    device_id: str
    subscription: Optional[str]
    rate_limit_daily: Optional[int]
    rate_limit_remaining: Optional[int]
    rate_limit_updated_at: Optional[datetime]
    username: Optional[str]
    email: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    expired_at: Optional[datetime]
    is_active: bool
    is_expired: bool
    rate_limit_percentage: float


# =============================================================================
# Collection Schemas
# =============================================================================


class AuthKeyList(BaseModel):
    """Paginated list of authentication keys."""

    items: list[AuthKeyMasked]
    total: int
    page: int
    page_size: int
    pages: int


class DashboardStats(BaseModel):
    """Dashboard statistics summary."""

    total_keys: int
    active_keys: int
    expired_keys: int
    deleted_keys: int
    keys_by_subscription: dict[str, int]
    rate_limit_usage: dict[str, int]
    daily_creation_trend: list[dict[str, int | str]]
