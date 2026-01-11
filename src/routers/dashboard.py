"""Dashboard router for analytics and statistics."""
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Request, Depends, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from services import get_dashboard_stats
from routers.auth import require_auth

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
templates = Jinja2Templates(directory="src/templates")


def parse_date_range(range_param: str) -> tuple[Optional[datetime], Optional[datetime]]:
    """
    Parse date range parameter.

    Args:
        range_param: Range parameter ("7d", "30d", "90d", or "custom")

    Returns:
        Tuple of (start_date, end_date)
    """
    now = datetime.utcnow()

    if range_param == "7d":
        return now - timedelta(days=7), now
    elif range_param == "30d":
        return now - timedelta(days=30), now
    elif range_param == "90d":
        return now - timedelta(days=90), now
    else:
        return None, None


@router.get("/", response_class=HTMLResponse)
async def dashboard_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
):
    """Display dashboard page."""
    # Get default stats (last 30 days)
    start_date, end_date = parse_date_range("30d")
    stats = await get_dashboard_stats(db, start_date, end_date)

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "current_user": current_user,
            "stats": stats,
            "selected_range": "30d",
        },
    )


@router.get("/stats", response_class=JSONResponse)
async def get_stats(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
    range: str = Query("30d", description="Date range: 7d, 30d, 90d, or custom"),
    start: Optional[str] = Query(None, description="Start date for custom range (ISO format)"),
    end: Optional[str] = Query(None, description="End date for custom range (ISO format)"),
):
    """Get dashboard statistics with date filtering."""
    # Parse date range
    if range == "custom" and start and end:
        try:
            start_date = datetime.fromisoformat(start.replace("Z", "+00:00"))
            end_date = datetime.fromisoformat(end.replace("Z", "+00:00"))
        except ValueError:
            start_date, end_date = parse_date_range("30d")
    else:
        start_date, end_date = parse_date_range(range)

    # Get stats
    stats = await get_dashboard_stats(db, start_date, end_date)

    return stats


@router.get("/stats/partial", response_class=HTMLResponse)
async def get_stats_partial(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
    range: str = Query("30d"),
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
):
    """Get stats cards partial for HTMX update."""
    # Parse date range
    if range == "custom" and start and end:
        try:
            start_date = datetime.fromisoformat(start.replace("Z", "+00:00"))
            end_date = datetime.fromisoformat(end.replace("Z", "+00:00"))
        except ValueError:
            start_date, end_date = parse_date_range("30d")
    else:
        start_date, end_date = parse_date_range(range)

    # Get stats
    stats = await get_dashboard_stats(db, start_date, end_date)

    # Check if it's an HTMX request
    is_htmx = request.headers.get("HX-Request") == "true"

    if is_htmx:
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
