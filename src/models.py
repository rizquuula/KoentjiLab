"""SQLAlchemy ORM models.

This module defines the database models using SQLAlchemy's declarative
base with type-annotated columns.
"""

from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from constants import DEFAULT_RATE_LIMIT_DAILY
from database import Base


class AuthenticationKey(Base):
    """Authentication key model for API key management.

    Stores API keys with associated metadata including rate limiting,
    user information, and audit timestamps.

    Attributes:
        id: Primary key.
        key: The unique API key string.
        device_id: Associated device identifier.
        subscription: Optional subscription tier.
        rate_limit_daily: Daily rate limit quota.
        rate_limit_remaining: Remaining requests for current period.
        rate_limit_updated_at: Last rate limit update timestamp.
        username: Optional associated username.
        email: Optional associated email.
        created_by: User who created the key.
        updated_by: User who last updated the key.
        deleted_by: User who deleted the key.
        created_at: Creation timestamp.
        updated_at: Last update timestamp.
        expired_at: Optional expiration timestamp.
        deleted_at: Soft delete timestamp.
    """

    __tablename__ = "authentication_key"

    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Key information
    key = Column(String(255), nullable=False, unique=True, index=True)
    device_id = Column(String(255), nullable=False, index=True)
    subscription = Column(String(255), nullable=True)

    # Rate limiting
    rate_limit_daily = Column(
        Integer,
        default=DEFAULT_RATE_LIMIT_DAILY,
        nullable=True,
    )
    rate_limit_remaining = Column(Integer, nullable=True)
    rate_limit_updated_at = Column(DateTime, nullable=True)

    # User information
    username = Column(String, nullable=True)
    email = Column(String, nullable=True)

    # Audit fields
    created_by = Column(String(100), nullable=True)
    updated_by = Column(String(100), nullable=True)
    deleted_by = Column(String(100), nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.utcnow)
    expired_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    def __repr__(self) -> str:
        """Return string representation of the key."""
        return f"<AuthenticationKey(id={self.id}, device_id={self.device_id})>"

    @property
    def is_active(self) -> bool:
        """Check if the key is active (not expired and not deleted).

        Returns:
            True if the key is active, False otherwise.
        """
        now = datetime.utcnow()
        return (
            self.deleted_at is None
            and (self.expired_at is None or self.expired_at > now)
        )

    @property
    def is_expired(self) -> bool:
        """Check if the key is expired.

        Returns:
            True if the key has expired, False otherwise.
        """
        if self.expired_at is None:
            return False
        return datetime.utcnow() > self.expired_at

    @property
    def rate_limit_percentage(self) -> float:
        """Calculate rate limit usage percentage.

        Returns:
            Percentage of rate limit used (0.0 to 100.0).
        """
        if self.rate_limit_daily is None or self.rate_limit_remaining is None:
            return 0.0
        if self.rate_limit_daily == 0:
            return 100.0
        used = self.rate_limit_daily - self.rate_limit_remaining
        return (used / self.rate_limit_daily) * 100
