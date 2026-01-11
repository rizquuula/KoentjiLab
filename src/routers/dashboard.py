"""Dashboard router for analytics and statistics.

This module provides routes for the main dashboard view and
statistics API endpoints with date range filtering.
"""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from constants import (
    DATE_RANGE_30_DAYS,
    DATE_RANGE_CUSTOM,
    DATE_RANGE_DAYS,
    HTMX_REQUEST_HEADER,
)
from database import get_db
from routers.auth import require_auth
from services import get_dashboard_stats

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
templates = Jinja2Templates(directory="src/templates")


# =============================================================================
# Helper Functions
# =============================================================================


def parse_date_range(
    range_param: str,
) -> tuple[Optional[datetime], Optional[datetime]]:
    """Parse date range parameter into datetime bounds.

    Args:
        range_param: Range parameter ("7d", "30d", "90d", or "custom").

    Returns:
        Tuple of (start_date, end_date). Both None for unknown ranges.
    """
    if range_param in DATE_RANGE_DAYS:
        now = datetime.utcnow()
        days = DATE_RANGE_DAYS[range_param]
        return now - timedelta(days=days), now

    return None, None


def _parse_custom_date_range(
    range_param: str,
    start: Optional[str],
    end: Optional[str],
) -> tuple[Optional[datetime], Optional[datetime]]:
    """Parse custom or preset date range.

    Args:
        range_param: Range preset or "custom".
        start: ISO format start date (for custom range).
        end: ISO format end date (for custom range).

    Returns:
        Tuple of (start_date, end_date).
    """
    if range_param == DATE_RANGE_CUSTOM and start and end:
        try:
            start_date = datetime.fromisoformat(start.replace("Z", "+00:00"))
            end_date = datetime.fromisoformat(end.replace("Z", "+00:00"))
            return start_date, end_date
        except ValueError:
            pass

    return parse_date_range(range_param)


def _is_htmx_request(request: Request) -> bool:
    """Check if the request is from HTMX.

    Args:
        request: The FastAPI request object.

    Returns:
        True if HTMX request, False otherwise.
    """
    return request.headers.get(HTMX_REQUEST_HEADER) == "true"


# =============================================================================
# Route Handlers
# =============================================================================


@router.get("/", response_class=HTMLResponse)
async def dashboard_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
):
    """Display main dashboard page with default statistics."""
    start_date, end_date = parse_date_range(DATE_RANGE_30_DAYS)
    stats = await get_dashboard_stats(db, start_date, end_date)

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "current_user": current_user,
            "stats": stats,
            "selected_range": DATE_RANGE_30_DAYS,
        },
    )


@router.get("/stats", response_class=JSONResponse)
async def get_stats(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
    range: str = Query(
        DATE_RANGE_30_DAYS,
        description="Date range: 7d, 30d, 90d, or custom",
    ),
    start: Optional[str] = Query(
        None,
        description="Start date for custom range (ISO format)",
    ),
    end: Optional[str] = Query(
        None,
        description="End date for custom range (ISO format)",
    ),
):
    """Get dashboard statistics as JSON with date filtering."""
    start_date, end_date = _parse_custom_date_range(range, start, end)

    # Default to 30d if parsing failed
    if start_date is None:
        start_date, end_date = parse_date_range(DATE_RANGE_30_DAYS)

    stats = await get_dashboard_stats(db, start_date, end_date)
    return stats


@router.get("/stats/partial", response_class=HTMLResponse)
async def get_stats_partial(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
    range: str = Query(DATE_RANGE_30_DAYS),
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
):
    """Get stats cards partial for HTMX update."""
    start_date, end_date = _parse_custom_date_range(range, start, end)

    # Default to 30d if parsing failed
    if start_date is None:
        start_date, end_date = parse_date_range(DATE_RANGE_30_DAYS)

    stats = await get_dashboard_stats(db, start_date, end_date)

    if _is_htmx_request(request):
        return templates.TemplateResponse(
            request=request,
            name="components/_stats_cards.html",
            context={"stats": stats},
        )

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "current_user": current_user,
            "stats": stats,
            "selected_range": range,
        },
    )
