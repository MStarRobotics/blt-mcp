"""Centralized runtime configuration for BLT-MCP."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    blt_base_url: str
    blt_api_key: str
    mcp_api_keys: list[str]
    mcp_client_key: str
    mcp_transport: str
    mcp_host: str
    mcp_port: int
    allowed_origins: list[str]
    auth_required: bool
    idempotency_cache_size: int
    idempotency_db_path: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            blt_base_url=os.getenv("BLT_BASE_URL", "https://www.bugheist.com"),
            blt_api_key=os.getenv("BLT_API_KEY", ""),
            mcp_api_keys=[
                k.strip()
                for k in os.getenv("MCP_API_KEYS", "demo-key-123").split(",")
                if k.strip()
            ],
            mcp_client_key=os.getenv("MCP_CLIENT_KEY", ""),
            mcp_transport=os.getenv("MCP_TRANSPORT", "stdio"),
            mcp_host=os.getenv("MCP_HOST", "0.0.0.0"),
            mcp_port=int(os.getenv("MCP_PORT", "8080")),
            allowed_origins=[
                o.strip()
                for o in os.getenv("ALLOWED_ORIGINS", "*").split(",")
                if o.strip()
            ],
            auth_required=_env_bool("MCP_AUTH_REQUIRED", default=False),
            idempotency_cache_size=int(os.getenv("IDEMPOTENCY_CACHE_SIZE", "1000")),
            idempotency_db_path=os.getenv(
                "IDEMPOTENCY_DB_PATH", ".blt_mcp_idempotency.sqlite3"
            ),
        )
