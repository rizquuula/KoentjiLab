"""KoentjiLab - Auth Key Management Dashboard.

Main application entry point that configures and runs the FastAPI application.
"""

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from config import get_settings
from exceptions import RedirectException
from routers import auth_router, dashboard_router, keys_router

# Initialize settings
settings = get_settings()

# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Auth Key Management Dashboard",
    debug=settings.DEBUG,
)

# Mount static files
app.mount("/static", StaticFiles(directory="src/static"), name="static")

# Setup templates
templates = Jinja2Templates(directory="src/templates")

# Include routers
app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(keys_router)


# =============================================================================
# Exception Handlers
# =============================================================================


@app.exception_handler(RedirectException)
async def redirect_exception_handler(
    request: Request,
    exc: RedirectException,
):
    """Handle redirect exceptions from dependencies."""
    return RedirectResponse(url=exc.url, status_code=exc.status_code)


# =============================================================================
# Root Routes
# =============================================================================


@app.get("/")
async def root(request: Request):
    """Redirect root to dashboard."""
    return RedirectResponse(url="/dashboard/")


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
    }


# =============================================================================
# Application Entry Point
# =============================================================================


def main() -> None:
    """Run the application with uvicorn."""
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )


if __name__ == "__main__":
    main()