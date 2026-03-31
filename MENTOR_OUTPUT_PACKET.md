# Mentor Output Packet (BLT-MCP)

Date: 31 March 2026

This is the quick evaluation packet for mentors.

## What was improved in this final pass

1. Persistent idempotency protection for destructive tools using SQLite.
2. Transport-level HTTP authentication checks for `/sse` and `/messages/`.
3. Centralized runtime configuration with explicit production toggles.
4. Additional tests for idempotency replay and HTTP auth helper behavior.

## Production controls now available

- `MCP_AUTH_REQUIRED=true` enables strict auth mode.
- `MCP_API_KEYS` controls allowed client keys.
- `IDEMPOTENCY_DB_PATH` controls persistent idempotency store location.
- `IDEMPOTENCY_CACHE_SIZE` controls max retained idempotency records.

## Fast verification commands

```bash
# tests
/Users/morningstar/Documents/files/.venv/bin/python -m pytest tests -q

# lint
/Users/morningstar/Documents/files/.venv/bin/python -m ruff check blt_mcp tests
```

## Expected result snapshot

- tests: 33 passed
- lint: all checks passed

## Why this matters for mentors

- Safer retries: destructive operations are replay-safe.
- Better security posture: ingress auth enforced in HTTP transport.
- Cleaner architecture: config and operational controls are explicit.
- More production-like behavior while keeping prototype velocity.
