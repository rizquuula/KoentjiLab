"""Authentication router for admin login/logout.

This module handles user authentication including session management,
login/logout functionality, and authentication dependencies.
"""

from fastapi import APIRouter, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from config import get_settings
from constants import SESSION_SALT
from exceptions import RedirectException

router = APIRouter(prefix="/auth", tags=["auth"])
templates = Jinja2Templates(directory="src/templates")
settings = get_settings()

# Session token serializer
_serializer = URLSafeTimedSerializer(settings.SECRET_KEY)


# =============================================================================
# Session Management Functions
# =============================================================================


def create_session_token(username: str) -> str:
    """Create a signed session token for the user.

    Args:
        username: The username to encode in the token.

    Returns:
        Signed session token string.
    """
    return _serializer.dumps(username, salt=SESSION_SALT)


def verify_session_token(token: str) -> str | None:
    """Verify and decode a session token.

    Args:
        token: The session token to verify.

    Returns:
        Username if valid, None if invalid or expired.
    """
    try:
        username = _serializer.loads(
            token,
            salt=SESSION_SALT,
            max_age=settings.SESSION_MAX_AGE,
        )
        return username
    except (BadSignature, SignatureExpired):
        return None


def get_current_user(request: Request) -> str | None:
    """Get the current authenticated user from session cookie.

    Args:
        request: The FastAPI request object.

    Returns:
        Username if authenticated, None otherwise.
    """
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not token:
        return None
    return verify_session_token(token)


def require_auth(request: Request) -> str:
    """Dependency to require authentication.

    Args:
        request: The FastAPI request object.

    Returns:
        Username of authenticated user.

    Raises:
        RedirectException: If not authenticated.
    """
    user = get_current_user(request)
    if not user:
        raise RedirectException(
            url="/auth/login",
            status_code=status.HTTP_303_SEE_OTHER,
        )
    return user


# =============================================================================
# Route Handlers
# =============================================================================


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Display login page.

    Redirects to dashboard if already authenticated.
    """
    if get_current_user(request):
        return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

    error = request.query_params.get("error")
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": error},
    )


@router.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    """Process login form submission.

    Validates credentials and creates session on success.
    """
    if username == settings.ADMIN_USERNAME and password == settings.ADMIN_PASSWORD:
        token = create_session_token(username)
        response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
        response.set_cookie(
            key=settings.SESSION_COOKIE_NAME,
            value=token,
            max_age=settings.SESSION_MAX_AGE,
            httponly=True,
            samesite="lax",
        )
        return response

    return RedirectResponse(
        url="/auth/login?error=Invalid+credentials",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/logout")
async def logout(request: Request):
    """Logout and clear session cookie."""
    response = RedirectResponse(
        url="/auth/login",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    response.delete_cookie(settings.SESSION_COOKIE_NAME)
    return response


@router.get("/check")
async def check_auth(request: Request):
    """Check if user is authenticated (for HTMX/API use)."""
    user = get_current_user(request)
    if user:
        return {"authenticated": True, "username": user}
    return {"authenticated": False}