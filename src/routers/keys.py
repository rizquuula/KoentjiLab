"""Router for authentication key management."""
from typing import Optional
from fastapi import APIRouter, Request, Depends, Form, Query
from fastapi.responses import HTMLResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from schemas import AuthKeyCreate, AuthKeyUpdate
from services import (
    list_keys,
    create_key,
    get_key,
    update_key,
    soft_delete_key,
    reset_rate_limit,
    mask_key,
)
from routers.auth import require_auth
import math

router = APIRouter(prefix="/keys", tags=["keys"])
templates = Jinja2Templates(directory="src/templates")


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
    """Display keys management page."""
    page_size = 20

    # Get keys
    keys_list, total = await list_keys(
        db,
        page=page,
        page_size=page_size,
        search=search,
        subscription=subscription,
        status=status_filter,
    )

    # Calculate pagination
    total_pages = math.ceil(total / page_size) if total > 0 else 1

    # Mask keys
    masked_keys = []
    for key in keys_list:
        masked_keys.append({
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
        })

    # Check if HTMX request for partial update
    is_htmx = request.headers.get("HX-Request") == "true"

    if is_htmx:
        # Return only the table partial
        return templates.TemplateResponse(
            request=request,
            name="keys/_table.html",
            context={
                "keys": masked_keys,
                "total": total,
                "page": page,
                "page_size": page_size,
                "pages": total_pages,
                "search": search,
                "subscription": subscription,
                "status_filter": status_filter,
            },
        )

    # Return full page
    return templates.TemplateResponse(
        request=request,
        name="keys/list.html",
        context={
            "current_user": current_user,
            "keys": masked_keys,
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": total_pages,
            "search": search,
            "subscription": subscription,
            "status_filter": status_filter,
        },
    )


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
    from datetime import datetime

    # Parse expired_at
    expired_dt = None
    if expired_at:
        try:
            expired_dt = datetime.fromisoformat(expired_at.replace("Z", "+00:00"))
        except ValueError:
            pass

    # Create key
    key_data = AuthKeyCreate(
        device_id=device_id,
        subscription=subscription or None,
        rate_limit_daily=rate_limit_daily,
        username=username or None,
        email=email or None,
        expired_at=expired_dt,
    )

    new_key = await create_key(db, key_data, created_by=current_user)
    await db.commit()

    # Return success response with the new key (shown once)
    response = templates.TemplateResponse(
        request=request,
        name="keys/_created.html",
        context={
            "key": new_key,
            "message": "API key created successfully!",
        },
    )

    # Add HX-Trigger header for toast notification
    response.headers["HX-Trigger"] = '{"showToast": {"message": "Key created successfully!", "type": "success"}}'

    return response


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
    from datetime import datetime

    # Parse expired_at
    expired_dt = None
    if expired_at:
        try:
            expired_dt = datetime.fromisoformat(expired_at.replace("Z", "+00:00"))
        except ValueError:
            pass

    # Update key
    key_data = AuthKeyUpdate(
        device_id=device_id,
        subscription=subscription,
        rate_limit_daily=rate_limit_daily,
        username=username,
        email=email,
        expired_at=expired_dt,
    )

    updated = await update_key(db, key_id, key_data, updated_by=current_user)
    if not updated:
        return Response(content="Key not found", status_code=404)

    await db.commit()

    # Return updated row
    masked_key = {
        "id": updated.id,
        "key_masked": mask_key(updated.key),
        "device_id": updated.device_id,
        "subscription": updated.subscription,
        "rate_limit_daily": updated.rate_limit_daily,
        "rate_limit_remaining": updated.rate_limit_remaining,
        "rate_limit_updated_at": updated.rate_limit_updated_at,
        "username": updated.username,
        "email": updated.email,
        "created_at": updated.created_at,
        "updated_at": updated.updated_at,
        "expired_at": updated.expired_at,
        "is_active": updated.is_active,
        "is_expired": updated.is_expired,
        "rate_limit_percentage": updated.rate_limit_percentage,
    }

    response = templates.TemplateResponse(
        request=request,
        name="keys/_row.html",
        context={"key": masked_key},
    )

    response.headers["HX-Trigger"] = '{"showToast": {"message": "Key updated successfully!", "type": "success"}}'

    return response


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

    # Return empty response (row will be removed by HTMX)
    response = Response(content="", status_code=200)
    response.headers["HX-Trigger"] = '{"showToast": {"message": "Key deleted successfully!", "type": "success"}}'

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

    # Return updated row
    masked_key = {
        "id": updated.id,
        "key_masked": mask_key(updated.key),
        "device_id": updated.device_id,
        "subscription": updated.subscription,
        "rate_limit_daily": updated.rate_limit_daily,
        "rate_limit_remaining": updated.rate_limit_remaining,
        "rate_limit_updated_at": updated.rate_limit_updated_at,
        "username": updated.username,
        "email": updated.email,
        "created_at": updated.created_at,
        "updated_at": updated.updated_at,
        "expired_at": updated.expired_at,
        "is_active": updated.is_active,
        "is_expired": updated.is_expired,
        "rate_limit_percentage": updated.rate_limit_percentage,
    }

    response = templates.TemplateResponse(
        request=request,
        name="keys/_row.html",
        context={"key": masked_key},
    )

    response.headers["HX-Trigger"] = '{"showToast": {"message": "Rate limit reset successfully!", "type": "success"}}'

    return response
