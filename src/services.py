"""Business logic and service layer."""
import secrets
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from models import AuthenticationKey
from schemas import AuthKeyCreate, AuthKeyUpdate


def generate_api_key(prefix: str = "klab") -> str:
    """
    Generate a cryptographically secure API key.

    Args:
        prefix: Prefix for the key (default: "klab")

    Returns:
        Generated API key with prefix
    """
    token = secrets.token_urlsafe(32)  # ~43 characters
    return f"{prefix}_{token}"


def mask_key(key: str) -> str:
    """
    Mask an API key for display.

    Args:
        key: Full API key

    Returns:
        Masked key showing prefix and last 4 characters
        Example: klab_****...****abc1
    """
    if "_" in key:
        prefix, token = key.split("_", 1)
        if len(token) > 8:
            return f"{prefix}_****...****{token[-4:]}"
        return f"{prefix}_****"
    return "****"


async def list_keys(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    subscription: Optional[str] = None,
    status: Optional[str] = None,  # "active", "expired", "deleted"
) -> tuple[list[AuthenticationKey], int]:
    """
    List authentication keys with pagination and filters.

    Args:
        db: Database session
        page: Page number (1-indexed)
        page_size: Number of items per page
        search: Search term for device_id, username, or email
        subscription: Filter by subscription type
        status: Filter by status (active, expired, deleted)

    Returns:
        Tuple of (list of keys, total count)
    """
    # Build query
    query = select(AuthenticationKey)

    # Apply filters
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

    if status == "active":
        conditions.append(AuthenticationKey.deleted_at.is_(None))
        conditions.append(
            or_(
                AuthenticationKey.expired_at.is_(None),
                AuthenticationKey.expired_at > datetime.utcnow(),
            )
        )
    elif status == "expired":
        conditions.append(AuthenticationKey.deleted_at.is_(None))
        conditions.append(AuthenticationKey.expired_at <= datetime.utcnow())
    elif status == "deleted":
        conditions.append(AuthenticationKey.deleted_at.isnot(None))

    if conditions:
        query = query.where(and_(*conditions))

    # Get total count
    count_query = select(func.count()).select_from(AuthenticationKey)
    if conditions:
        count_query = count_query.where(and_(*conditions))

    result = await db.execute(count_query)
    total = result.scalar() or 0

    # Apply pagination and ordering
    query = query.order_by(AuthenticationKey.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(query)
    keys = result.scalars().all()

    return list(keys), total


async def create_key(
    db: AsyncSession,
    key_data: AuthKeyCreate,
    created_by: str = "admin",
) -> AuthenticationKey:
    """
    Create a new authentication key.

    Args:
        db: Database session
        key_data: Key creation data
        created_by: User creating the key

    Returns:
        Created authentication key
    """
    # Generate unique API key
    api_key = generate_api_key()

    # Create model instance
    db_key = AuthenticationKey(
        key=api_key,
        device_id=key_data.device_id,
        subscription=key_data.subscription,
        rate_limit_daily=key_data.rate_limit_daily or 6000,
        rate_limit_remaining=key_data.rate_limit_daily or 6000,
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
    """
    Get an authentication key by ID.

    Args:
        db: Database session
        key_id: Key ID

    Returns:
        Authentication key or None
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
    """
    Update an authentication key.

    Args:
        db: Database session
        key_id: Key ID
        key_data: Update data
        updated_by: User updating the key

    Returns:
        Updated authentication key or None
    """
    db_key = await get_key(db, key_id)
    if not db_key:
        return None

    # Update fields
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
    """
    Soft delete an authentication key.

    Args:
        db: Database session
        key_id: Key ID
        deleted_by: User deleting the key

    Returns:
        Deleted authentication key or None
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
    """
    Reset the rate limit for a key.

    Args:
        db: Database session
        key_id: Key ID
        updated_by: User resetting the limit

    Returns:
        Updated authentication key or None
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


async def get_dashboard_stats(
    db: AsyncSession,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> dict:
    """
    Get dashboard statistics with optional date filtering.

    Args:
        db: Database session
        start_date: Start date for filtering
        end_date: End date for filtering

    Returns:
        Dictionary with statistics
    """
    now = datetime.utcnow()

    # Build base query with date filter
    date_conditions = []
    if start_date:
        date_conditions.append(AuthenticationKey.created_at >= start_date)
    if end_date:
        date_conditions.append(AuthenticationKey.created_at <= end_date)

    # Total keys
    total_query = select(func.count()).select_from(AuthenticationKey)
    if date_conditions:
        total_query = total_query.where(and_(*date_conditions))
    result = await db.execute(total_query)
    total_keys = result.scalar() or 0

    # Active keys
    active_query = select(func.count()).select_from(AuthenticationKey).where(
        and_(
            AuthenticationKey.deleted_at.is_(None),
            or_(
                AuthenticationKey.expired_at.is_(None),
                AuthenticationKey.expired_at > now,
            ),
            *date_conditions,
        )
    )
    result = await db.execute(active_query)
    active_keys = result.scalar() or 0

    # Expired keys
    expired_query = select(func.count()).select_from(AuthenticationKey).where(
        and_(
            AuthenticationKey.deleted_at.is_(None),
            AuthenticationKey.expired_at.isnot(None),
            AuthenticationKey.expired_at <= now,
            *date_conditions,
        )
    )
    result = await db.execute(expired_query)
    expired_keys = result.scalar() or 0

    # Deleted keys
    deleted_query = select(func.count()).select_from(AuthenticationKey).where(
        and_(
            AuthenticationKey.deleted_at.isnot(None),
            *date_conditions,
        )
    )
    result = await db.execute(deleted_query)
    deleted_keys = result.scalar() or 0

    # Keys by subscription
    subscription_query = select(
        AuthenticationKey.subscription,
        func.count(AuthenticationKey.id),
    ).group_by(AuthenticationKey.subscription)
    if date_conditions:
        subscription_query = subscription_query.where(and_(*date_conditions))

    result = await db.execute(subscription_query)
    keys_by_subscription = {
        sub or "None": count for sub, count in result.all()
    }

    # Rate limit usage distribution
    rate_limit_query = select(AuthenticationKey).where(
        and_(
            AuthenticationKey.deleted_at.is_(None),
            AuthenticationKey.rate_limit_daily.isnot(None),
            AuthenticationKey.rate_limit_remaining.isnot(None),
            *date_conditions,
        )
    )
    result = await db.execute(rate_limit_query)
    keys = result.scalars().all()

    rate_limit_usage = {
        "0-25%": 0,
        "25-50%": 0,
        "50-75%": 0,
        "75-100%": 0,
    }

    for key in keys:
        percentage = key.rate_limit_percentage
        if percentage <= 25:
            rate_limit_usage["0-25%"] += 1
        elif percentage <= 50:
            rate_limit_usage["25-50%"] += 1
        elif percentage <= 75:
            rate_limit_usage["50-75%"] += 1
        else:
            rate_limit_usage["75-100%"] += 1

    # Daily creation trend (last 30 days or within date range)
    trend_start = start_date or (now - timedelta(days=30))
    trend_end = end_date or now

    trend_query = select(
        func.date(AuthenticationKey.created_at).label("date"),
        func.count(AuthenticationKey.id).label("count"),
    ).where(
        and_(
            AuthenticationKey.created_at >= trend_start,
            AuthenticationKey.created_at <= trend_end,
        )
    ).group_by(func.date(AuthenticationKey.created_at)).order_by(func.date(AuthenticationKey.created_at))

    result = await db.execute(trend_query)
    daily_creation_trend = [
        {"date": str(date), "count": count}
        for date, count in result.all()
    ]

    return {
        "total_keys": total_keys,
        "active_keys": active_keys,
        "expired_keys": expired_keys,
        "deleted_keys": deleted_keys,
        "keys_by_subscription": keys_by_subscription,
        "rate_limit_usage": rate_limit_usage,
        "daily_creation_trend": daily_creation_trend,
    }
