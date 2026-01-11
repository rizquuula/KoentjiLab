"""Pydantic schemas for request/response models."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, EmailStr


class AuthKeyBase(BaseModel):
    """Base schema for authentication key."""
    device_id: str = Field(..., min_length=1, max_length=255)
    subscription: Optional[str] = Field(None, max_length=255)
    rate_limit_daily: Optional[int] = Field(6000, ge=0)
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    expired_at: Optional[datetime] = None


class AuthKeyCreate(AuthKeyBase):
    """Schema for creating a new authentication key."""
    pass


class AuthKeyUpdate(BaseModel):
    """Schema for updating an authentication key."""
    device_id: Optional[str] = Field(None, min_length=1, max_length=255)
    subscription: Optional[str] = Field(None, max_length=255)
    rate_limit_daily: Optional[int] = Field(None, ge=0)
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    expired_at: Optional[datetime] = None


class AuthKeyResponse(BaseModel):
    """Schema for authentication key response."""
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

    class Config:
        from_attributes = True


class AuthKeyMasked(BaseModel):
    """Schema for authentication key with masked key."""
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

    class Config:
        from_attributes = True


class AuthKeyList(BaseModel):
    """Schema for paginated authentication key list."""
    items: list[AuthKeyMasked]
    total: int
    page: int
    page_size: int
    pages: int


class DashboardStats(BaseModel):
    """Schema for dashboard statistics."""
    total_keys: int
    active_keys: int
    expired_keys: int
    deleted_keys: int
    keys_by_subscription: dict[str, int]
    rate_limit_usage: dict[str, int]
    daily_creation_trend: list[dict[str, int | str]]
