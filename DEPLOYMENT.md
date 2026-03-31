# BLT-MCP Deployment Guide

This guide covers practical deployment for BLT-MCP, from local validation to production rollout.

## 1) Validate locally first

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
pytest -q
```

Run in stdio mode:

```bash
python -m blt_mcp
```

Run in HTTP mode:

```bash
MCP_TRANSPORT=http python -m blt_mcp
```

## 2) Environment variables

Required:

- `BLT_API_KEY`

Common optional values:

- `MCP_API_KEYS`
- `BLT_BASE_URL` (default `https://www.bugheist.com`)
- `MCP_TRANSPORT` (`stdio` or `http`)
- `MCP_HOST` (default `0.0.0.0`)
- `MCP_PORT` (default `8080`)
- `LOG_LEVEL` (default `INFO`)

Example:

```bash
export BLT_API_KEY="your-token"
export MCP_TRANSPORT="http"
export MCP_API_KEYS="key-one,key-two"
export MCP_HOST="0.0.0.0"
export MCP_PORT="8080"
export LOG_LEVEL="INFO"
```

## 3) Container workflow

Build:

```bash
docker build -t blt-mcp:0.1.0 .
```

Run:

```bash
docker run \
  --name blt-mcp \
  -e BLT_API_KEY="your-token" \
  -e MCP_TRANSPORT="http" \
  -e MCP_API_KEYS="key-one" \
  -p 8080:8080 \
  blt-mcp:0.1.0
```

Verify:

```bash
curl http://localhost:8080/health
curl http://localhost:8080/capabilities
```

## 4) Cloud baseline checklist

1. store secrets in platform secret storage
2. expose HTTP port only in HTTP transport mode
3. attach health probes to `/health`
4. centralize logs
5. terminate TLS at the edge

## 5) Security checklist

1. rotate `BLT_API_KEY` and `MCP_API_KEYS` regularly
2. use separate keys per environment
3. keep debug logging disabled in production
4. restrict inbound traffic where possible
5. avoid returning internal diagnostics to clients

## 6) Troubleshooting

| Symptom | Likely cause | Quick check |
|---|---|---|
| `auth_missing` | missing API key | verify `BLT_API_KEY` |
| `unreachable` | upstream/network issue | test DNS and egress |
| `rate_limited` | burst traffic | reduce rate and retry |
| health endpoint fails | startup/config issue | inspect logs and port mapping |

## 7) Rollback

Because BLT-MCP is stateless, rollback is simple:

1. redeploy previous image tag
2. restore previous environment variables
3. verify `/health` and one resource read
4. reopen traffic

## 8) Hardening backlog

- durable idempotency backend for write operations
- strict route-level auth audit for HTTP handlers
- richer telemetry for latency/error visibility
- repeatable load-test baseline per release
