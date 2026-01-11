"""SQLAlchemy models."""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime
from database import Base


class AuthenticationKey(Base):
    """Authentication key model matching the existing database schema."""

    __tablename__ = "authentication_key"

    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # Key information
    key = Column(String(255), nullable=False, unique=True, index=True)
    device_id = Column(String(255), nullable=False, index=True)
    subscription = Column(String(255), nullable=True)

    # Rate limiting
    rate_limit_daily = Column(Integer, default=6000, nullable=True)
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
        return f"<AuthenticationKey(id={self.id}, device_id={self.device_id})>"

    @property
    def is_active(self) -> bool:
        """Check if the key is active (not expired and not deleted)."""
        now = datetime.utcnow()
        return (
            self.deleted_at is None and
            (self.expired_at is None or self.expired_at > now)
        )

    @property
    def is_expired(self) -> bool:
        """Check if the key is expired."""
        if self.expired_at is None:
            return False
        return datetime.utcnow() > self.expired_at

    @property
    def rate_limit_percentage(self) -> float:
        """Calculate rate limit usage percentage."""
        if self.rate_limit_daily is None or self.rate_limit_remaining is None:
            return 0.0
        if self.rate_limit_daily == 0:
            return 100.0
        used = self.rate_limit_daily - self.rate_limit_remaining
        return (used / self.rate_limit_daily) * 100
