"""HTTP auth helpers decoupled from transport framework imports."""

from __future__ import annotations

from collections.abc import Mapping

from .auth import APIKeyAuth


def extract_auth_key(headers: Mapping[str, str]) -> str:
    bearer = headers.get("authorization", "")
    if bearer.lower().startswith("bearer "):
        return bearer.split(" ", 1)[1].strip()
    return headers.get("x-api-key", "").strip()


def is_authorized(
    headers: Mapping[str, str],
    auth_required: bool,
    auth: APIKeyAuth,
) -> bool:
    if not auth_required:
        return True
    key = extract_auth_key(headers)
    return bool(key) and auth.validate(key)
