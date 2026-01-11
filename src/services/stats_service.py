"""Statistics and dashboard service.

This module provides aggregated statistics and analytics
for the dashboard views.
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from constants import (
    DEFAULT_TREND_DAYS,
    RATE_LIMIT_BUCKETS,
    SUBSCRIPTION_NONE_LABEL,
)
from models import AuthenticationKey


async def get_dashboard_stats(
    db: AsyncSession,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> dict:
    """Get dashboard statistics with optional date filtering.

    Args:
        db: Database session.
        start_date: Start date for filtering.
        end_date: End date for filtering.

    Returns:
        Dictionary containing:
        - total_keys: Total number of keys
        - active_keys: Number of active (non-expired, non-deleted) keys
        - expired_keys: Number of expired keys
        - deleted_keys: Number of soft-deleted keys
        - keys_by_subscription: Distribution by subscription type
        - rate_limit_usage: Distribution by rate limit usage percentage
        - daily_creation_trend: Daily key creation counts
    """
    now = datetime.utcnow()
    date_conditions = _build_date_conditions(start_date, end_date)

    # Gather all statistics concurrently-safe
    total_keys = await _get_total_keys(db, date_conditions)
    active_keys = await _get_active_keys(db, now, date_conditions)
    expired_keys = await _get_expired_keys(db, now, date_conditions)
    deleted_keys = await _get_deleted_keys(db, date_conditions)
    keys_by_subscription = await _get_keys_by_subscription(db, date_conditions)
    rate_limit_usage = await _get_rate_limit_usage(db, date_conditions)
    daily_creation_trend = await _get_daily_creation_trend(
        db, start_date, end_date, now
    )

    return {
        "total_keys": total_keys,
        "active_keys": active_keys,
        "expired_keys": expired_keys,
        "deleted_keys": deleted_keys,
        "keys_by_subscription": keys_by_subscription,
        "rate_limit_usage": rate_limit_usage,
        "daily_creation_trend": daily_creation_trend,
    }


# =============================================================================
# Private Helper Functions
# =============================================================================


def _build_date_conditions(
    start_date: Optional[datetime],
    end_date: Optional[datetime],
) -> list:
    """Build date filter conditions.

    Args:
        start_date: Start date for filtering.
        end_date: End date for filtering.

    Returns:
        List of SQLAlchemy filter conditions.
    """
    conditions = []
    if start_date:
        conditions.append(AuthenticationKey.created_at >= start_date)
    if end_date:
        conditions.append(AuthenticationKey.created_at <= end_date)
    return conditions


async def _get_total_keys(db: AsyncSession, date_conditions: list) -> int:
    """Get total count of keys."""
    query = select(func.count()).select_from(AuthenticationKey)
    if date_conditions:
        query = query.where(and_(*date_conditions))
    result = await db.execute(query)
    return result.scalar() or 0


async def _get_active_keys(
    db: AsyncSession,
    now: datetime,
    date_conditions: list,
) -> int:
    """Get count of active (non-expired, non-deleted) keys."""
    query = select(func.count()).select_from(AuthenticationKey).where(
        and_(
            AuthenticationKey.deleted_at.is_(None),
            or_(
                AuthenticationKey.expired_at.is_(None),
                AuthenticationKey.expired_at > now,
            ),
            *date_conditions,
        )
    )
    result = await db.execute(query)
    return result.scalar() or 0


async def _get_expired_keys(
    db: AsyncSession,
    now: datetime,
    date_conditions: list,
) -> int:
    """Get count of expired keys."""
    query = select(func.count()).select_from(AuthenticationKey).where(
        and_(
            AuthenticationKey.deleted_at.is_(None),
            AuthenticationKey.expired_at.isnot(None),
            AuthenticationKey.expired_at <= now,
            *date_conditions,
        )
    )
    result = await db.execute(query)
    return result.scalar() or 0


async def _get_deleted_keys(db: AsyncSession, date_conditions: list) -> int:
    """Get count of soft-deleted keys."""
    query = select(func.count()).select_from(AuthenticationKey).where(
        and_(
            AuthenticationKey.deleted_at.isnot(None),
            *date_conditions,
        )
    )
    result = await db.execute(query)
    return result.scalar() or 0


async def _get_keys_by_subscription(
    db: AsyncSession,
    date_conditions: list,
) -> dict[str, int]:
    """Get distribution of keys by subscription type."""
    query = select(
        AuthenticationKey.subscription,
        func.count(AuthenticationKey.id),
    ).group_by(AuthenticationKey.subscription)

    if date_conditions:
        query = query.where(and_(*date_conditions))

    result = await db.execute(query)
    return {
        sub or SUBSCRIPTION_NONE_LABEL: count
        for sub, count in result.all()
    }


async def _get_rate_limit_usage(
    db: AsyncSession,
    date_conditions: list,
) -> dict[str, int]:
    """Get distribution of rate limit usage across keys."""
    query = select(AuthenticationKey).where(
        and_(
            AuthenticationKey.deleted_at.is_(None),
            AuthenticationKey.rate_limit_daily.isnot(None),
            AuthenticationKey.rate_limit_remaining.isnot(None),
            *date_conditions,
        )
    )
    result = await db.execute(query)
    keys = result.scalars().all()

    # Initialize buckets
    usage = {bucket: 0 for bucket in RATE_LIMIT_BUCKETS}

    for key in keys:
        percentage = key.rate_limit_percentage
        if percentage <= 25:
            usage["0-25%"] += 1
        elif percentage <= 50:
            usage["25-50%"] += 1
        elif percentage <= 75:
            usage["50-75%"] += 1
        else:
            usage["75-100%"] += 1

    return usage


async def _get_daily_creation_trend(
    db: AsyncSession,
    start_date: Optional[datetime],
    end_date: Optional[datetime],
    now: datetime,
) -> list[dict[str, int | str]]:
    """Get daily key creation trend."""
    trend_start = start_date or (now - timedelta(days=DEFAULT_TREND_DAYS))
    trend_end = end_date or now

    query = (
        select(
            func.date(AuthenticationKey.created_at).label("date"),
            func.count(AuthenticationKey.id).label("count"),
        )
        .where(
            and_(
                AuthenticationKey.created_at >= trend_start,
                AuthenticationKey.created_at <= trend_end,
            )
        )
        .group_by(func.date(AuthenticationKey.created_at))
        .order_by(func.date(AuthenticationKey.created_at))
    )

    result = await db.execute(query)
    return [
        {"date": str(date), "count": count}
        for date, count in result.all()
    ]
