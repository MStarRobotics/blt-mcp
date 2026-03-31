"""
Authentication
==============
Supports two auth modes:
  1. API key  — simple, for CLI/IDE integrations
  2. OAuth 2.0 — for web integrations (token introspection)
"""

import hashlib
import logging
import os
import time
from functools import wraps
from typing import Callable

import httpx

logger = logging.getLogger("blt-mcp.auth")


class APIKeyAuth:
    """
    Validates MCP client API keys.
    Keys are stored as SHA-256 hashes in the valid_keys list.
    """

    def __init__(self, valid_keys: list[str]):
        # Store hashed keys only — never plaintext in memory
        self._hashed = {self._hash(k) for k in valid_keys}

    @staticmethod
    def _hash(key: str) -> str:
        return hashlib.sha256(key.strip().encode()).hexdigest()

    def validate(self, key: str) -> bool:
        result = self._hash(key) in self._hashed
        if not result:
            logger.warning("Auth failure: invalid API key presented")
        return result


class OAuthTokenValidator:
    """
    Validates OAuth 2.0 Bearer tokens via BLT's token introspection endpoint.
    Falls back gracefully if introspection is unavailable.
    """

    def __init__(self, introspection_url: str, client_id: str, client_secret: str):
        self._url = introspection_url
        self._client_id = client_id
        self._client_secret = client_secret
        self._cache: dict[str, tuple[bool, float]] = {}  # token → (valid, expires_at)
        self._cache_ttl = 60  # seconds

    async def validate(self, token: str) -> bool:
        # Check cache first
        if token in self._cache:
            valid, expires_at = self._cache[token]
            if time.time() < expires_at:
                return valid

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(
                    self._url,
                    data={"token": token},
                    auth=(self._client_id, self._client_secret),
                )
                if resp.status_code != 200:
                    logger.warning("Token introspection returned %d", resp.status_code)
                    return False

                data = resp.json()
                valid = data.get("active", False)
                self._cache[token] = (valid, time.time() + self._cache_ttl)
                return valid

        except Exception as exc:
            logger.error("OAuth introspection error: %s", exc)
            # Fail closed on auth errors
            return False


def require_auth(auth: APIKeyAuth):
    """Decorator that validates the API key in the MCP request context."""
    def decorator(fn: Callable):
        @wraps(fn)
        async def wrapper(*args, **kwargs):
            # In the real MCP server the key comes from request headers.
            # For the stdio transport, the key is set via env at startup.
            key = os.getenv("MCP_CLIENT_KEY", "")
            if not auth.validate(key):
                raise PermissionError("Invalid or missing MCP API key")
            return await fn(*args, **kwargs)
        return wrapper
    return decorator
