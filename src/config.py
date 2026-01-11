"""Application configuration using Pydantic Settings.

This module provides type-safe configuration management using pydantic-settings,
with automatic environment variable loading and validation.
"""

from functools import lru_cache
from typing import Optional

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

from constants import SESSION_MAX_AGE_SECONDS


class Settings(BaseSettings):
    """Application settings loaded from environment variables.

    Uses pydantic-settings for type-safe configuration with automatic
    environment variable parsing and validation.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Database Configuration
    DB_HOST: str = Field(default="localhost", description="Database host")
    DB_DATABASE: str = Field(default="koentjilab", description="Database name")
    DB_USER: str = Field(default="postgres", description="Database user")
    DB_PASSWORD: str = Field(default="", description="Database password")
    DB_PORT: int = Field(default=5432, description="Database port")

    # Admin Credentials
    ADMIN_USERNAME: str = Field(default="admin", description="Admin username")
    ADMIN_PASSWORD: str = Field(default="admin", description="Admin password")

    # Security
    SECRET_KEY: str = Field(
        default="change-me-in-production-minimum-32-characters",
        description="Secret key for session signing",
        min_length=32,
    )
    SESSION_COOKIE_NAME: str = Field(
        default="koentjilab_session",
        description="Name of the session cookie",
    )
    SESSION_MAX_AGE: int = Field(
        default=SESSION_MAX_AGE_SECONDS,
        description="Session max age in seconds",
    )

    # Application
    DEBUG: bool = Field(default=False, description="Enable debug mode")
    APP_NAME: str = Field(default="KoentjiLab", description="Application name")
    APP_VERSION: str = Field(default="0.1.0", description="Application version")

    @computed_field
    @property
    def DATABASE_URL(self) -> str:
        """Construct the async database URL from components."""
        return (
            f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_DATABASE}"
        )


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance.

    Returns:
        Cached Settings instance loaded from environment.
    """
    return Settings()