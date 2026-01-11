"""Authentication router for admin login/logout."""
from fastapi import APIRouter, Request, Form, status
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from config import get_settings


class RedirectException(Exception):
    """Exception for redirecting in dependencies."""

    def __init__(self, url: str, status_code: int = status.HTTP_303_SEE_OTHER):
        self.url = url
        self.status_code = status_code
        super().__init__(f"Redirect to {url}")

router = APIRouter(prefix="/auth", tags=["auth"])
templates = Jinja2Templates(directory="src/templates")
settings = get_settings()

# Session serializer
serializer = URLSafeTimedSerializer(settings.SECRET_KEY)


def create_session_token(username: str) -> str:
    """Create a signed session token."""
    return serializer.dumps(username, salt="session")


def verify_session_token(token: str) -> str | None:
    """Verify and decode a session token."""
    try:
        username = serializer.loads(
            token,
            salt="session",
            max_age=settings.SESSION_MAX_AGE,
        )
        return username
    except (BadSignature, SignatureExpired):
        return None


def get_current_user(request: Request) -> str | None:
    """Get the current authenticated user from session cookie."""
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not token:
        return None
    return verify_session_token(token)


def require_auth(request: Request) -> str:
    """Dependency to require authentication."""
    user = get_current_user(request)
    if not user:
        raise RedirectException(url="/auth/login", status_code=status.HTTP_303_SEE_OTHER)
    return user


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    """Display login page."""
    # If already logged in, redirect to dashboard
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
    """Process login form."""
    # Validate credentials
    if username == settings.ADMIN_USERNAME and password == settings.ADMIN_PASSWORD:
        # Create session token
        token = create_session_token(username)

        # Create response with redirect
        response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
        response.set_cookie(
            key=settings.SESSION_COOKIE_NAME,
            value=token,
            max_age=settings.SESSION_MAX_AGE,
            httponly=True,
            samesite="lax",
        )
        return response

    # Invalid credentials
    return RedirectResponse(
        url="/auth/login?error=Invalid+credentials",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.post("/logout")
async def logout(request: Request):
    """Logout and clear session."""
    response = RedirectResponse(url="/auth/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(settings.SESSION_COOKIE_NAME)
    return response


@router.get("/check")
async def check_auth(request: Request):
    """Check if user is authenticated (for HTMX)."""
    user = get_current_user(request)
    if user:
        return {"authenticated": True, "username": user}
    return {"authenticated": False}