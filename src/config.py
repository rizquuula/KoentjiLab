"""Application configuration from environment variables."""
import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()


class Settings:
    """Application settings loaded from environment variables."""

    # Database
    DB_HOST: str = os.getenv("DB_HOST")
    DB_DATABASE: str = os.getenv("DB_DATABASE")
    DB_USER: str = os.getenv("DB_USER")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD")
    DB_PORT: str = os.getenv("DB_PORT")

    DATABASE_URL: str = f"postgresql+asyncpg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_DATABASE}"

    # Admin Credentials
    ADMIN_USERNAME: str = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "admin")

    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me-in-production-minimum-32-characters")
    SESSION_COOKIE_NAME: str = "koentjilab_session"
    SESSION_MAX_AGE: int = 86400  # 24 hours in seconds

    # Application
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    APP_NAME: str = "KoentjiLab"
    APP_VERSION: str = "0.1.0"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()