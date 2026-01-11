"""Custom exceptions for the application.

This module centralizes all custom exceptions to provide clear error handling
and consistent exception patterns across the codebase.
"""

from fastapi import status


class AppException(Exception):
    """Base exception for application-specific errors."""

    def __init__(self, message: str = "An error occurred"):
        self.message = message
        super().__init__(self.message)


class RedirectException(Exception):
    """Exception for triggering HTTP redirects in dependencies.

    This exception is caught by a custom exception handler in the FastAPI app
    to perform redirects from within dependencies or other contexts where
    returning a response directly is not possible.

    Attributes:
        url: The URL to redirect to.
        status_code: HTTP status code for the redirect (default: 303 See Other).
    """

    def __init__(
        self,
        url: str,
        status_code: int = status.HTTP_303_SEE_OTHER,
    ):
        self.url = url
        self.status_code = status_code
        super().__init__(f"Redirect to {url}")


class AuthenticationError(AppException):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message)


class KeyNotFoundError(AppException):
    """Raised when an authentication key is not found."""

    def __init__(self, key_id: int):
        self.key_id = key_id
        super().__init__(f"Authentication key with id {key_id} not found")


class InvalidDateRangeError(AppException):
    """Raised when an invalid date range is provided."""

    def __init__(self, message: str = "Invalid date range provided"):
        super().__init__(message)


class DatabaseError(AppException):
    """Raised when a database operation fails."""

    def __init__(self, message: str = "Database operation failed"):
        super().__init__(message)
