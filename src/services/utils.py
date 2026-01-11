"""Utility functions for services.

This module contains helper functions used across multiple services,
such as API key generation and masking.
"""

import secrets
from typing import Final

from constants import API_KEY_PREFIX, API_KEY_TOKEN_LENGTH

# Key masking constants
_KEY_SEPARATOR: Final[str] = "_"
_MASK_PATTERN: Final[str] = "****...****"
_VISIBLE_SUFFIX_LENGTH: Final[int] = 4
_MIN_TOKEN_LENGTH_FOR_SUFFIX: Final[int] = 8
_FULL_MASK: Final[str] = "****"


def generate_api_key(prefix: str = API_KEY_PREFIX) -> str:
    """Generate a cryptographically secure API key.

    Creates a URL-safe random token and combines it with the specified prefix.

    Args:
        prefix: Prefix for the key (default: "klab").

    Returns:
        Generated API key in format "{prefix}_{token}".

    Example:
        >>> key = generate_api_key()
        >>> key.startswith("klab_")
        True
    """
    token = secrets.token_urlsafe(API_KEY_TOKEN_LENGTH)
    return f"{prefix}{_KEY_SEPARATOR}{token}"


def mask_key(key: str) -> str:
    """Mask an API key for safe display.

    Preserves the prefix and last few characters of the token while
    masking the middle portion.

    Args:
        key: Full API key to mask.

    Returns:
        Masked key showing prefix and last 4 characters.

    Example:
        >>> mask_key("klab_abc123xyz789")
        'klab_****...****789'
    """
    if _KEY_SEPARATOR not in key:
        return _FULL_MASK

    prefix, token = key.split(_KEY_SEPARATOR, 1)

    if len(token) > _MIN_TOKEN_LENGTH_FOR_SUFFIX:
        suffix = token[-_VISIBLE_SUFFIX_LENGTH:]
        return f"{prefix}{_KEY_SEPARATOR}{_MASK_PATTERN}{suffix}"

    return f"{prefix}{_KEY_SEPARATOR}{_FULL_MASK}"
