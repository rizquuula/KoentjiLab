"""Router for authentication key management.

This module provides CRUD routes for authentication keys including
listing, creating, updating, deleting, and rate limit management.
"""

import math
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from constants import DEFAULT_PAGE_SIZE, HTMX_REQUEST_HEADER, HTMX_TRIGGER_HEADER
from database import get_db
from routers.auth import require_auth
from schemas import AuthKeyCreate, AuthKeyUpdate
from services import (
    create_key,
    get_key,
    list_keys,
    mask_key,
    reset_rate_limit,
    soft_delete_key,
    update_key,
)

router = APIRouter(prefix="/keys", tags=["keys"])
templates = Jinja2Templates(directory="src/templates")


# =============================================================================
# Helper Functions
# =============================================================================


def _is_htmx_request(request: Request) -> bool:
    """Check if the request is from HTMX."""
    return request.headers.get(HTMX_REQUEST_HEADER) == "true"


def _create_masked_key_dict(key) -> dict:
    """Create a dictionary with masked key data for templates.

    Args:
        key: AuthenticationKey model instance.

    Returns:
        Dictionary with masked key and all display properties.
    """
    return {
        "id": key.id,
        "key_masked": mask_key(key.key),
        "device_id": key.device_id,
        "subscription": key.subscription,
        "rate_limit_daily": key.rate_limit_daily,
        "rate_limit_remaining": key.rate_limit_remaining,
        "rate_limit_updated_at": key.rate_limit_updated_at,
        "username": key.username,
        "email": key.email,
        "created_at": key.created_at,
        "updated_at": key.updated_at,
        "expired_at": key.expired_at,
        "is_active": key.is_active,
        "is_expired": key.is_expired,
        "rate_limit_percentage": key.rate_limit_percentage,
    }


def _parse_expired_at(expired_at: Optional[str]) -> Optional[datetime]:
    """Parse expired_at form field to datetime.

    Args:
        expired_at: ISO format date string or None.

    Returns:
        Parsed datetime or None.
    """
    if not expired_at:
        return None
    try:
        return datetime.fromisoformat(expired_at.replace("Z", "+00:00"))
    except ValueError:
        return None


def _create_toast_header(message: str, toast_type: str = "success") -> str:
    """Create HX-Trigger header for toast notifications.

    Args:
        message: Toast message to display.
        toast_type: Type of toast (success, error, etc.).

    Returns:
        JSON string for HX-Trigger header.
    """
    import json
    return json.dumps({"showToast": {"message": message, "type": toast_type}})


# =============================================================================
# Route Handlers - List & Read
# =============================================================================


@router.get("/", response_class=HTMLResponse)
async def keys_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
    page: int = Query(1, ge=1),
    search: Optional[str] = Query(None),
    subscription: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
):
    """Display keys management page with filtering and pagination."""
    keys_list, total = await list_keys(
        db,
        page=page,
        page_size=DEFAULT_PAGE_SIZE,
        search=search,
        subscription=subscription,
        status=status_filter,
    )

    total_pages = math.ceil(total / DEFAULT_PAGE_SIZE) if total > 0 else 1
    masked_keys = [_create_masked_key_dict(key) for key in keys_list]

    context = {
        "keys": masked_keys,
        "total": total,
        "page": page,
        "page_size": DEFAULT_PAGE_SIZE,
        "pages": total_pages,
        "search": search,
        "subscription": subscription,
        "status_filter": status_filter,
    }

    if _is_htmx_request(request):
        return templates.TemplateResponse(
            request=request,
            name="keys/_table.html",
            context=context,
        )

    return templates.TemplateResponse(
        request=request,
        name="keys/list.html",
        context={"current_user": current_user, **context},
    )


@router.get("/{key_id}/reveal", response_class=HTMLResponse)
async def reveal_key(
    request: Request,
    key_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
):
    """Reveal the full API key."""
    key = await get_key(db, key_id)
    if not key:
        return Response(content="Key not found", status_code=404)

    return Response(content=key.key, media_type="text/plain")


@router.get("/{key_id}/edit", response_class=HTMLResponse)
async def edit_key_form(
    request: Request,
    key_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
):
    """Get edit form for a key."""
    key = await get_key(db, key_id)
    if not key:
        return Response(content="Key not found", status_code=404)

    return templates.TemplateResponse(
        request=request,
        name="keys/_form.html",
        context={"key": key, "action": "edit"},
    )


# =============================================================================
# Route Handlers - Create
# =============================================================================


@router.post("/", response_class=HTMLResponse)
async def create_key_endpoint(
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
    device_id: str = Form(...),
    subscription: Optional[str] = Form(None),
    rate_limit_daily: int = Form(6000),
    username: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    expired_at: Optional[str] = Form(None),
):
    """Create a new authentication key."""
    key_data = AuthKeyCreate(
        device_id=device_id,
        subscription=subscription or None,
        rate_limit_daily=rate_limit_daily,
        username=username or None,
        email=email or None,
        expired_at=_parse_expired_at(expired_at),
    )

    new_key = await create_key(db, key_data, created_by=current_user)
    await db.commit()

    response = templates.TemplateResponse(
        request=request,
        name="keys/_created.html",
        context={
            "key": new_key,
            "message": "API key created successfully!",
        },
    )
    response.headers[HTMX_TRIGGER_HEADER] = _create_toast_header(
        "Key created successfully!"
    )

    return response


# =============================================================================
# Route Handlers - Update
# =============================================================================


@router.put("/{key_id}", response_class=HTMLResponse)
async def update_key_endpoint(
    request: Request,
    key_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
    device_id: Optional[str] = Form(None),
    subscription: Optional[str] = Form(None),
    rate_limit_daily: Optional[int] = Form(None),
    username: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    expired_at: Optional[str] = Form(None),
):
    """Update an authentication key."""
    key_data = AuthKeyUpdate(
        device_id=device_id,
        subscription=subscription,
        rate_limit_daily=rate_limit_daily,
        username=username,
        email=email,
        expired_at=_parse_expired_at(expired_at),
    )

    updated = await update_key(db, key_id, key_data, updated_by=current_user)
    if not updated:
        return Response(content="Key not found", status_code=404)

    await db.commit()

    response = templates.TemplateResponse(
        request=request,
        name="keys/_row.html",
        context={"key": _create_masked_key_dict(updated)},
    )
    response.headers[HTMX_TRIGGER_HEADER] = _create_toast_header(
        "Key updated successfully!"
    )

    return response


@router.post("/{key_id}/reset-rate-limit", response_class=HTMLResponse)
async def reset_rate_limit_endpoint(
    request: Request,
    key_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
):
    """Reset rate limit for a key."""
    updated = await reset_rate_limit(db, key_id, updated_by=current_user)
    if not updated:
        return Response(content="Key not found", status_code=404)

    await db.commit()

    response = templates.TemplateResponse(
        request=request,
        name="keys/_row.html",
        context={"key": _create_masked_key_dict(updated)},
    )
    response.headers[HTMX_TRIGGER_HEADER] = _create_toast_header(
        "Rate limit reset successfully!"
    )

    return response


# =============================================================================
# Route Handlers - Delete
# =============================================================================


@router.delete("/{key_id}", response_class=HTMLResponse)
async def delete_key_endpoint(
    request: Request,
    key_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(require_auth),
):
    """Soft delete an authentication key."""
    deleted = await soft_delete_key(db, key_id, deleted_by=current_user)
    if not deleted:
        return Response(content="Key not found", status_code=404)

    await db.commit()

    response = Response(content="", status_code=200)
    response.headers[HTMX_TRIGGER_HEADER] = _create_toast_header(
        "Key deleted successfully!"
    )

    return response
