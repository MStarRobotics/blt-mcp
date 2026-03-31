"""
HTTP/SSE Transport
==================
Runs BLT-MCP over HTTP with Server-Sent Events.
This allows web-based MCP clients to connect.

Start with: MCP_TRANSPORT=http python -m blt_mcp
"""

import logging

import uvicorn  # type: ignore[import-not-found]
from mcp.server.sse import SseServerTransport  # type: ignore[import-untyped]
from starlette.applications import Starlette  # type: ignore[import-not-found]
from starlette.middleware import Middleware  # type: ignore[import-not-found]
from starlette.middleware.cors import CORSMiddleware  # type: ignore[import-not-found]
from starlette.requests import Request  # type: ignore[import-not-found]
from starlette.responses import JSONResponse  # type: ignore[import-not-found]
from starlette.routing import Route  # type: ignore[import-not-found]

from .auth import APIKeyAuth
from .config import Settings
from .http_auth import is_authorized

logger = logging.getLogger("blt-mcp.http")
settings = Settings.from_env()
auth = APIKeyAuth(valid_keys=settings.mcp_api_keys)


def build_app(server):
    sse_transport = SseServerTransport("/messages/")

    async def handle_sse(request: Request):
        """SSE endpoint — MCP client connects here and streams messages."""
        if not is_authorized(request.headers, settings.auth_required, auth):
            return JSONResponse(
                {"error": "unauthorized", "message": "Missing or invalid API key"},
                status_code=401,
            )
        logger.info("SSE client connected from %s", request.client)
        async with sse_transport.connect_sse(
            request.scope, request.receive, request._send
        ) as streams:
            await server.run(
                streams[0],
                streams[1],
                server.create_initialization_options(),
            )

    def health(request: Request):
        return JSONResponse(
            {"status": "ok", "server": "blt-mcp", "version": "0.1.0"}
        )

    def capabilities(request: Request):
        """Return server capabilities for discovery."""
        return JSONResponse({
            "server": "blt-mcp",
            "version": "0.1.0",
            "transports": ["stdio", "http-sse"],
            "resources": True,
            "tools": True,
            "prompts": True,
        })

    async def handle_message(request: Request):
        """POST endpoint for client-to-server MCP messages."""
        if not is_authorized(request.headers, settings.auth_required, auth):
            return JSONResponse(
                {"error": "unauthorized", "message": "Missing or invalid API key"},
                status_code=401,
            )
        return await sse_transport.handle_post_message(request)

    app = Starlette(
        routes=[
            Route("/health", health),
            Route("/capabilities", capabilities),
            Route("/sse", handle_sse),
            Route("/messages/", handle_message, methods=["POST"]),
        ],
        middleware=[
            Middleware(
                CORSMiddleware,
                allow_origins=settings.allowed_origins,
                allow_methods=["GET", "POST"],
                allow_headers=["Authorization", "Content-Type"],
            )
        ],
    )
    return app


async def run_http(server):
    app = build_app(server)
    host = settings.mcp_host
    port = settings.mcp_port
    logger.info("BLT-MCP HTTP/SSE server starting on %s:%d", host, port)
    config = uvicorn.Config(app, host=host, port=port, log_level="info")
    server_instance = uvicorn.Server(config)
    await server_instance.serve()
