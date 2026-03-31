# BLT-MCP Deployment Guide

This guide covers deploying BLT-MCP to production environments.

---

## Quick Start (Local Development)

### Prerequisites
- Python 3.11+
- Git
- pip/poetry

### Setup

```bash
# Clone the repository
git clone https://github.com/MStarRobotics/blt-mcp
cd blt-mcp

# Install dependencies
pip install -e ".[dev]"

# Configure environment
cp .env.example .env
# Edit .env with your BLT_API_KEY

# Run health check
python -m pytest tests/test_health_check.py -v

# Start server (stdio mode)
python -m blt_mcp

# Or HTTP/SSE mode
MCP_TRANSPORT=http python -m blt_mcp
```

---

## Docker Deployment

### Build Image

```bash
docker build -t blt-mcp:0.1.0 .
```

### Run Locally

```bash
docker run \
  --name blt-mcp \
  -e BLT_API_KEY="your-api-key" \
  -e MCP_API_KEYS="demo-key-123" \
  -p 8080:8080 \
  blt-mcp:0.1.0
```

### Verify Health

```bash
curl http://localhost:8080/health
# Expected: {"status": "ok", "server": "blt-mcp", "version": "0.1.0"}
```

### Docker Compose (with Mock API)

```yaml
version: '3.9'
services:
  blt-mcp:
    build: .
    ports:
      - "8080:8080"
    environment:
      BLT_API_KEY: "test-key"
      MCP_API_KEYS: "demo-key-123"
      BLT_BASE_URL: "https://www.bugheist.com"
      MCP_TRANSPORT: "http"
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

Run with: `docker-compose up`

---

## Cloud Deployment

### Heroku

```bash
# Install Heroku CLI
brew install heroku/brew/heroku

# Login
heroku login

# Create app
heroku create blt-mcp-<your-name>

# Set environment variables
heroku config:set BLT_API_KEY="your-token" -a blt-mcp-<your-name>
heroku config:set MCP_API_KEYS="demo-key-123" -a blt-mcp-<your-name>
heroku config:set MCP_TRANSPORT="http" -a blt-mcp-<your-name>

# Deploy
git push heroku main

# Check logs
heroku logs --tail -a blt-mcp-<your-name>

# Visit app
heroku open -a blt-mcp-<your-name>
```

### Railway

```bash
# Install Railway CLI
npm i -g @railway/cli

# Login
railway login

# Create project
railway init

# Set environment variables
railway variables set BLT_API_KEY="your-token"
railway variables set MCP_API_KEYS="demo-key-123"
railway variables set MCP_TRANSPORT="http"

# Deploy
railway up

# View logs
railway logs

# Get public URL
railway link
```

### Google Cloud Run

```bash
# Authenticate
gcloud auth login
gcloud config set project PROJECT_ID

# Build and push image
gcloud builds submit --tag gcr.io/PROJECT_ID/blt-mcp

# Deploy
gcloud run deploy blt-mcp \
  --image gcr.io/PROJECT_ID/blt-mcp \
  --platform managed \
  --region us-central1 \
  --set-env-vars BLT_API_KEY="your-token" \
  --set-env-vars MCP_API_KEYS="demo-key-123" \
  --allow-unauthenticated

# Get service URL
gcloud run services describe blt-mcp --region us-central1
```

### AWS Lambda (Future)

```bash
# Use serverless framework or AWS SAM
# Requires HTTP to WebSocket adapter for SSE
# See: https://github.com/aws-samples/aws-lambda-sse
```

---

## Environment Variables

| Variable | Required | Default | Example |
|----------|----------|---------|---------|
| `BLT_API_KEY` | Yes | — | `token_abc123...` |
| `MCP_API_KEYS` | No | `demo-key-123` | `key1,key2,key3` |
| `BLT_BASE_URL` | No | `https://www.bugheist.com` | `https://bugheist.com` |
| `MCP_TRANSPORT` | No | `stdio` | `http`, `stdio` |
| `MCP_HOST` | No | `0.0.0.0` | `localhost` |
| `MCP_PORT` | No | `8080` | `8080` |
| `LOG_LEVEL` | No | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |

---

## Health Checks & Monitoring

### Health Endpoint

```bash
# Stdio mode: automatic startup check
# HTTP mode:
curl http://localhost:8080/health
```

### Capabilities Discovery

```bash
curl http://localhost:8080/capabilities
# Returns: resources, tools, prompts, transports
```

### Logs & Debugging

Enable debug logs:
```bash
MCP_TRANSPORT=http LOG_LEVEL=DEBUG python -m blt_mcp
```

Common error patterns:
- `auth_expired` — BLT API key needs refresh
- `auth_missing` — BLT_API_KEY env var not set
- `unreachable` — BLT API down or network error
- `rate_limited` — Exceeded 60 req/min; retry after N seconds

---

## Load Testing

With Apache Bench:
```bash
# Test 100 requests, 10 concurrent
ab -n 100 -c 10 http://localhost:8081/capabilities
```

With k6:
```javascript
// Set in load-test.js then: k6 run load-test.js
import http from 'k6/http';
export default function() {
  http.get('http://localhost:8080/health');
}
```

---

## Security Considerations

1. **API Key Rotation**: Rotate BLT_API_KEY regularly
2. **MCP Key Management**: Use different MCP_API_KEYS per client
3. **HTTPS**: Always use HTTPS in production
4. **Rate Limiting**: Client respects 60 req/min; set upstream limits too
5. **Error Messages**: Don't expose internals in production errors

### Firewall Rules Example

```
Allow: POST to /sse, /messages/
Allow: GET to /health, /capabilities
Block: POST to /messages/ from untrusted IPs
Rate limit: 100 req/s per IP
```

---

## Monitoring & Tracing

### Application Insights (Azure)

```python
from applicationinsights import TelemetryClient
# Integrate in server.py for production monitoring
```

### Datadog

```bash
# Set Datadog env variables
export DD_TRACE_ENABLED=true
export DD_SERVICE=blt-mcp
export DD_ENV=production
```

### Prometheus Metrics (Future)

Currently not exposed; can add `/metrics` endpoint.

---

## Scaling

For high-traffic scenarios:

1. **Horizontal**: Deploy multiple instances behind load balancer
2. **Caching**: Redis cache for leaderboard/stats (slow-changing data)
3. **Async**: Currently fully async; can parallelize multiple tool calls
4. **Database**: Client already batches and paginates efficiently

---

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `Connection refused` | Server not running | `python -m blt_mcp` or check process |
| `auth_missing` | No API key | Set `BLT_API_KEY` env var |
| `unreachable` | Network isolated | Check firewall, proxy settings |
| `rate_limited` | Hit rate limit | Wait 60s, use smaller limits |
| `health_check_failed` | Endpoint wrong | Verify `BLT_BASE_URL` |

---

## Rollback & Recovery

### Database Rollback
N/A — MCP is stateless

### Configuration Rollback
```bash
# Previous env
export BLT_API_KEY="old-key"
export MCP_TRANSPORT="http"
# Restart server
```

### Blue-Green Deployment

```bash
# Blue (old)
docker run --name blt-mcp-blue ...

# Green (new)
docker run --name blt-mcp-green ...

# Switch traffic to green, then stop blue
```

---

## Support & Issues

For deployment issues:
1. Check [GitHub Issues](https://github.com/MStarRobotics/blt-mcp/issues)
2. Review logs with `LOG_LEVEL=DEBUG`
3. Test health check: `curl /health`
4. Verify BLT API is accessible: `curl https://www.bugheist.com/api/v1/stats/`

---

**Last Updated:** March 31, 2026  
**Maintained By:** OWASP BLT Team  
