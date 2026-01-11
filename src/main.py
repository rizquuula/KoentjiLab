"""KoentjiLab - Auth Key Management Dashboard."""
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from config import get_settings
from routers import auth, dashboard, keys
from routers.auth import RedirectException

# Initialize settings
settings = get_settings()

# Create FastAPI app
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
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(keys.router)


@app.exception_handler(RedirectException)
async def redirect_exception_handler(request: Request, exc: RedirectException):
    """Handle redirect exceptions."""
    return RedirectResponse(url=exc.url, status_code=exc.status_code)


@app.get("/")
async def root(request: Request):
    """Redirect to dashboard."""
    return RedirectResponse(url="/dashboard/")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "version": settings.APP_VERSION}


def main():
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