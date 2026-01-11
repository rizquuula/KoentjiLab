"""Key management service.

This module provides CRUD operations for authentication keys,
encapsulating all database interactions related to key management.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from constants import (
    DEFAULT_RATE_LIMIT_DAILY,
    STATUS_ACTIVE,
    STATUS_EXPIRED,
    STATUS_DELETED,
)
from models import AuthenticationKey
from schemas import AuthKeyCreate, AuthKeyUpdate
from services.utils import generate_api_key


async def list_keys(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    subscription: Optional[str] = None,
    status: Optional[str] = None,
) -> tuple[list[AuthenticationKey], int]:
    """List authentication keys with pagination and filters.

    Args:
        db: Database session.
        page: Page number (1-indexed).
        page_size: Number of items per page.
        search: Search term for device_id, username, or email.
        subscription: Filter by subscription type.
        status: Filter by status ("active", "expired", "deleted").

    Returns:
        Tuple of (list of keys, total count).
    """
    query = select(AuthenticationKey)
    conditions = _build_filter_conditions(search, subscription, status)

    if conditions:
        query = query.where(and_(*conditions))

    # Get total count
    total = await _get_filtered_count(db, conditions)

    # Apply pagination and ordering
    query = (
        query
        .order_by(AuthenticationKey.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    result = await db.execute(query)
    keys = result.scalars().all()

    return list(keys), total


async def create_key(
    db: AsyncSession,
    key_data: AuthKeyCreate,
    created_by: str = "admin",
) -> AuthenticationKey:
    """Create a new authentication key.

    Args:
        db: Database session.
        key_data: Key creation data.
        created_by: User creating the key.

    Returns:
        Created authentication key.
    """
    api_key = generate_api_key()
    rate_limit = key_data.rate_limit_daily or DEFAULT_RATE_LIMIT_DAILY

    db_key = AuthenticationKey(
        key=api_key,
        device_id=key_data.device_id,
        subscription=key_data.subscription,
        rate_limit_daily=rate_limit,
        rate_limit_remaining=rate_limit,
        rate_limit_updated_at=datetime.utcnow(),
        username=key_data.username,
        email=key_data.email,
        expired_at=key_data.expired_at,
        created_by=created_by,
    )

    db.add(db_key)
    await db.flush()
    await db.refresh(db_key)

    return db_key


async def get_key(db: AsyncSession, key_id: int) -> Optional[AuthenticationKey]:
    """Get an authentication key by ID.

    Args:
        db: Database session.
        key_id: Key ID.

    Returns:
        Authentication key or None if not found.
    """
    result = await db.execute(
        select(AuthenticationKey).where(AuthenticationKey.id == key_id)
    )
    return result.scalar_one_or_none()


async def update_key(
    db: AsyncSession,
    key_id: int,
    key_data: AuthKeyUpdate,
    updated_by: str = "admin",
) -> Optional[AuthenticationKey]:
    """Update an authentication key.

    Args:
        db: Database session.
        key_id: Key ID.
        key_data: Update data.
        updated_by: User updating the key.

    Returns:
        Updated authentication key or None if not found.
    """
    db_key = await get_key(db, key_id)
    if not db_key:
        return None

    update_data = key_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_key, field, value)

    db_key.updated_by = updated_by
    db_key.updated_at = datetime.utcnow()

    await db.flush()
    await db.refresh(db_key)

    return db_key


async def soft_delete_key(
    db: AsyncSession,
    key_id: int,
    deleted_by: str = "admin",
) -> Optional[AuthenticationKey]:
    """Soft delete an authentication key.

    Args:
        db: Database session.
        key_id: Key ID.
        deleted_by: User deleting the key.

    Returns:
        Deleted authentication key or None if not found.
    """
    db_key = await get_key(db, key_id)
    if not db_key:
        return None

    db_key.deleted_at = datetime.utcnow()
    db_key.deleted_by = deleted_by

    await db.flush()
    await db.refresh(db_key)

    return db_key


async def reset_rate_limit(
    db: AsyncSession,
    key_id: int,
    updated_by: str = "admin",
) -> Optional[AuthenticationKey]:
    """Reset the rate limit for a key.

    Args:
        db: Database session.
        key_id: Key ID.
        updated_by: User resetting the limit.

    Returns:
        Updated authentication key or None if not found.
    """
    db_key = await get_key(db, key_id)
    if not db_key:
        return None

    db_key.rate_limit_remaining = db_key.rate_limit_daily
    db_key.rate_limit_updated_at = datetime.utcnow()
    db_key.updated_by = updated_by
    db_key.updated_at = datetime.utcnow()

    await db.flush()
    await db.refresh(db_key)

    return db_key


# =============================================================================
# Private Helper Functions
# =============================================================================


def _build_filter_conditions(
    search: Optional[str],
    subscription: Optional[str],
    status: Optional[str],
) -> list:
    """Build SQLAlchemy filter conditions based on parameters.

    Args:
        search: Search term for device_id, username, or email.
        subscription: Filter by subscription type.
        status: Filter by status.

    Returns:
        List of SQLAlchemy filter conditions.
    """
    conditions = []

    if search:
        search_pattern = f"%{search}%"
        conditions.append(
            or_(
                AuthenticationKey.device_id.ilike(search_pattern),
                AuthenticationKey.username.ilike(search_pattern),
                AuthenticationKey.email.ilike(search_pattern),
            )
        )

    if subscription:
        conditions.append(AuthenticationKey.subscription == subscription)

    if status == STATUS_ACTIVE:
        conditions.append(AuthenticationKey.deleted_at.is_(None))
        conditions.append(
            or_(
                AuthenticationKey.expired_at.is_(None),
                AuthenticationKey.expired_at > datetime.utcnow(),
            )
        )
    elif status == STATUS_EXPIRED:
        conditions.append(AuthenticationKey.deleted_at.is_(None))
        conditions.append(AuthenticationKey.expired_at <= datetime.utcnow())
    elif status == STATUS_DELETED:
        conditions.append(AuthenticationKey.deleted_at.isnot(None))

    return conditions


async def _get_filtered_count(
    db: AsyncSession,
    conditions: list,
) -> int:
    """Get total count of keys matching the filter conditions.

    Args:
        db: Database session.
        conditions: SQLAlchemy filter conditions.

    Returns:
        Total count of matching keys.
    """
    count_query = select(func.count()).select_from(AuthenticationKey)
    if conditions:
        count_query = count_query.where(and_(*conditions))

    result = await db.execute(count_query)
    return result.scalar() or 0
