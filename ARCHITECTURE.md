# BLT-MCP Architecture

This document describes how BLT-MCP is organized and why the current structure was chosen.

## System overview

BLT-MCP sits between MCP clients and the BLT API.

1. A client sends requests over `stdio` or `http`.
2. The server routes each request to resources, tools, or prompts.
3. The BLT client module performs upstream API calls.
4. The server returns normalized JSON responses.

## Module boundaries

### Protocol and transport

- `blt_mcp/server.py`
- `blt_mcp/http_server.py`

Responsibilities:

- MCP method registration and dispatch
- stdio and HTTP/SSE transport handling
- health and capabilities endpoints in HTTP mode

### MCP domain surface

- `blt_mcp/resources.py`
- `blt_mcp/tools.py`
- `blt_mcp/prompts.py`

Responsibilities:

- resources: read-only URI-backed data access
- tools: callable operations, including write actions
- prompts: reusable templates for common BLT workflows

### BLT integration client

- `blt_mcp/blt_client.py`

Responsibilities:

- async API requests
- retry/backoff behavior for transient failures
- rate-limit-aware handling
- structured exception mapping

### Authentication and guardrails

- `blt_mcp/auth.py`

Responsibilities:

- API key/token validation
- fail-closed auth checks
- centralized request authorization behavior

## Why resources and tools are separate

This separation is deliberate:

- resources are read-only and safe to call repeatedly
- tools can modify state and require stronger control

That boundary improves both safety and clarity for users and agent clients.

## Error model

BLT-MCP returns structured errors instead of raw stack traces.

Common fields:

- `error` or `error_code`
- `message`
- `suggestion`

This keeps downstream error handling predictable.

## Reliability choices in the current implementation

- async request flow
- exponential-backoff retries
- client-side rate-limit handling
- pagination support on list endpoints
- startup health checks

## Security posture

Current strengths:

- explicit auth validation paths
- fail-closed behavior
- clear read/write separation
- controlled error response shape

Recommended next hardening steps:

1. enforce route-level auth consistently across all HTTP handlers
2. add durable idempotency storage for write operations
3. add richer telemetry for production observability

## Extension points

Natural follow-on work:

- metrics endpoint for monitoring
- persistent idempotency backend
- expanded BLT ecosystem resources as APIs mature
- optional websocket transport for client scenarios that need it

## Summary

The architecture favors clarity and maintainability: explicit boundaries, predictable behavior, and practical reliability defaults.
