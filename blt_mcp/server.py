"""
BLT-MCP: Model Context Protocol Server for OWASP BLT
======================================================
Implements MCP spec over HTTP/SSE and stdio transports.
Exposes Resources, Tools, and Prompts for the full BLT ecosystem.

Author: Sourav Rajak (github.com/MStarRobotics)
GSoC 2026 Prototype — OWASP BLT-MCP
"""

import asyncio
import json
import logging
from typing import Any

from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    GetPromptResult,
    Prompt,
    Resource,
    TextContent,
    Tool,
)

from .auth import APIKeyAuth
from .blt_client import BLTClient
from .config import Settings
from .prompts import PROMPT_DEFINITIONS, render_prompt
from .resources import get_resource
from .tools import TOOL_DEFINITIONS, execute_tool

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("blt-mcp")
JSON_MIME = "application/json"

# ── Server bootstrap ──────────────────────────────────────────────────────────

server = Server("blt-mcp")
settings = Settings.from_env()
blt = BLTClient(
    base_url=settings.blt_base_url,
    api_key=settings.blt_api_key,
)
auth = APIKeyAuth(valid_keys=settings.mcp_api_keys)


def _enforce_auth_if_required() -> None:
    """Enforce auth when MCP_AUTH_REQUIRED=true for production deployments."""
    if not settings.auth_required:
        return
    if settings.mcp_transport == "http":
        return
    if not auth.validate(settings.mcp_client_key):
        raise PermissionError(
            "Authentication required. Set MCP_CLIENT_KEY "
            "to a value present in MCP_API_KEYS."
        )


# ── Resources  (read-only, blt:// URIs) ──────────────────────────────────────

@server.list_resources()
async def list_resources() -> list[Resource]:
    """Expose all BLT data as MCP Resources via blt:// URIs."""
    return [
        # ── Core Resources ────────────────────────────────────────────────────────
        Resource(
            uri="blt://issues",
            name="BLT Issues",
            description="All open vulnerability reports on OWASP BLT",
            mimeType=JSON_MIME,
        ),
        Resource(
            uri="blt://issues/{issue_id}",
            name="BLT Issue Detail",
            description="Single issue with full metadata",
            mimeType=JSON_MIME,
        ),
        Resource(
            uri="blt://leaderboard",
            name="BLT Leaderboard",
            description="Top contributors ranked by BACON tokens",
            mimeType=JSON_MIME,
        ),
        Resource(
            uri="blt://contributors",
            name="BLT Contributors",
            description="All registered BLT contributors with stats",
            mimeType=JSON_MIME,
        ),
        Resource(
            uri="blt://projects",
            name="BLT Projects",
            description="Registered organisations and their bug bounty programs",
            mimeType=JSON_MIME,
        ),
        Resource(
            uri="blt://rewards",
            name="BLT BACON Rewards",
            description="BACON token balances and transaction history",
            mimeType=JSON_MIME,
        ),
        Resource(
            uri="blt://stats",
            name="BLT Platform Stats",
            description="Aggregate platform metrics: total issues, users, payouts",
            mimeType=JSON_MIME,
        ),
        # ── Ecosystem Resources ────────────────────────────────────────────────────
        Resource(
            uri="blt://hunts",
            name="BLT Hunts",
            description="Bug bounty hunt events (tournaments) from github.com/OWASP-BLT/BLT",
            mimeType=JSON_MIME,
        ),
        Resource(
            uri="blt://hunts/{hunt_id}",
            name="BLT Hunt Detail",
            description="Single hunt event with details and leaderboard",
            mimeType=JSON_MIME,
        ),
        Resource(
            uri="blt://ecosystem",
            name="BLT Ecosystem Info",
            description="Integration info for BLT-related projects (Rewards, CLI, Flutter, Monitor, OWASP-Projects)",
            mimeType=JSON_MIME,
        ),
        # ── Reference Resources ────────────────────────────────────────────────────
        Resource(
            uri="blt://api-endpoints",
            name="BLT API Endpoints",
            description="Documented public API endpoints from bugheist.com/api/v1/",
            mimeType=JSON_MIME,
        ),
    ]


@server.read_resource()
async def read_resource(uri: str) -> str:
    """Fetch and return the resource content for a given blt:// URI."""
    _enforce_auth_if_required()
    logger.info("Resource requested: %s", uri)
    data = await get_resource(blt, uri)
    return json.dumps(data, indent=2, default=str)


# ── Tools  (actions that modify BLT state) ───────────────────────────────────

@server.list_tools()
async def list_tools() -> list[Tool]:
    """Return every available BLT action as an MCP Tool."""
    return TOOL_DEFINITIONS


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Dispatch a tool call to the BLT API."""
    _enforce_auth_if_required()
    logger.info("Tool called: %s | args=%s", name, arguments)
    result = await execute_tool(blt, name, arguments)
    output = json.dumps(result, indent=2, default=str)
    return [TextContent(type="text", text=output)]


# ── Prompts  (reusable task templates) ───────────────────────────────────────

@server.list_prompts()
async def list_prompts() -> list[Prompt]:
    """Expose BLT-specific prompt templates for AI agents."""
    return PROMPT_DEFINITIONS


@server.get_prompt()
async def get_prompt(name: str, arguments: dict[str, str] | None) -> GetPromptResult:
    """Render a named prompt template with the given arguments."""
    _enforce_auth_if_required()
    logger.info("Prompt requested: %s | args=%s", name, arguments)
    return render_prompt(name, arguments or {})


# ── Entry points ──────────────────────────────────────────────────────────────

async def health_check():
    """Verify BLT API is reachable before starting server."""
    try:
        logger.info("Running health check...")
        result = await blt.health_check()
        logger.info("✓ BLT API health check OK: %s", result)
        return True
    except Exception as e:
        logger.warning(
            "Health check failed: %s "
            "(server will continue but resource access may fail)",
            e,
        )
        return False


async def run_stdio():
    """Run BLT-MCP over stdio (default — works with Claude Desktop & MCP CLI)."""
    logger.info("BLT-MCP starting in stdio mode")

    # Run health check
    await health_check()

    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="blt-mcp",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=None,
                    experimental_capabilities={},
                ),
            ),
        )


def main():
    """CLI entrypoint — detects transport from env var."""
    transport = settings.mcp_transport
    if transport == "stdio":
        asyncio.run(run_stdio())
    else:
        # HTTP/SSE transport handled by http_server.py
        from .http_server import run_http
        asyncio.run(run_http(server))


if __name__ == "__main__":
    main()
