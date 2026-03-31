# BLT-MCP Architecture & Design Decisions

This document explains the design rationale behind BLT-MCP and how it implements the 
[Model Context Protocol](https://modelcontextprotocol.io) specification to provide 
secure, production-ready access to the OWASP BLT ecosystem.

---

## System Overview

### 3-Tier Architecture

```
┌─────────────────────────────────────────────────┐
│          Client Layer                           │
│  ┌──────────────────────────────────────────┐   │
│  │ Claude Desktop / VS Code / Agent CLI     │   │
│  │ (Any MCP-compatible client)              │   │
│  └──────────────────────────────────────────┘   │
└──────────────────┬──────────────────────────────┘
                   │ (JSON-RPC 2.0)
                   │ stdio / HTTP / SSE
                   │
┌──────────────────▼──────────────────────────────┐
│          Protocol Layer (BLT-MCP)               │
│  ┌──────────────────────────────────────────┐   │
│  │ Initialize      / Complete Protocol      │   │
│  │ List Resources  / Read Resource          │   │
│  │ List Tools      / Call Tool              │   │
│  │ List Prompts    / Get Prompt             │   │
│  └──────────────────────────────────────────┘   │
│  Transport: stdio (Claude Desktop)              │
│  Transport: HTTP/SSE (web clients)              │
│  Transport: WebSocket (future)                  │
└──────────────────┬──────────────────────────────┘
                   │ (HTTP REST)
                   │ API Keys / OAuth tokens
                   │
┌──────────────────▼──────────────────────────────┐
│          API Layer (BLT Client)                 │
│  ┌──────────────────────────────────────────┐   │
│  │ Rate Limiter (60 req/min, token-bucket)  │   │
│  │ Retry Logic (3x, exponential backoff)    │   │
│  │ Error Handler (structured responses)     │   │
│  │ Health Check (startup verification)      │   │
│  └──────────────────────────────────────────┘   │
└──────────────────┬──────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────┐
│      OWASP BLT REST API                         │
│  ┌──────────────────────────────────────────┐   │
│  │ https://www.bugheist.com/api/v1/         │   │
│  │  • Issues (Django ORM models)            │   │
│  │  • Leaderboard (aggregated BACON)        │   │
│  │  • Contributors (user profiles)          │   │
│  │  • Rewards (transaction ledger)          │   │
│  │  • Projects (organisations)              │   │
│  │  • Hunts (tournaments / events)          │   │
│  └──────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
```

### Key Layers Explained

**1. Client Layer**
- Supported: Claude Desktop (stdio), web browsers (HTTP/SSE), custom agents
- MCP clients initiate JSON-RPC requests and process structured responses
- Clients operate in read-only (`Resources`, `Prompts`) or state-modifying (`Tools`) mode

**2. Protocol Layer (BLT-MCP Server)**
- Implements MCP spec: JSON-RPC 2.0, JSON Schema validation, resource URIs
- Dispatches JSON-RPC methods to resource/tool handlers
- Manages authentication via API keys (hashed) and OAuth tokens
- Supports 3 transports: stdio (default), HTTP, SSE (streaming)
- Health check system validates BLT API accessibility at startup

**3. API Layer (BLT Client)**
- Async HTTP client (`httpx`) with connection pooling
- Rate limiting: token-bucket algorithm (60 requests/minute)
- Retry logic: exponential backoff (1s, 2s, 4s, 8s cap) on transient failures (429, 50x)
- Structured error responses with context (error_code, message, suggestion)
- Logging hooks for debugging and observability

**4. API Layer (OWASP BLT)**
- Django REST Framework monolith
- Token authentication + OAuth 2.0 support
- RDBMS backend (PostgreSQL typical)
- 6-7 core endpoints (issues, leaderboard, contributors, rewards, projects, hunts, stats)

---

## Core Components

### 1. BLT Client (`blt_client.py`)

**Responsibility**: Async HTTP wrapper around bugheist.com/api/v1/ with resilience patterns.

**Key Classes**:

```python
# Error hierarchy for AI agent context
class BLTAPIError(Exception):
    """Base error with error_code, message, http_status, context, suggestion."""
    error_code: str  # e.g., "RATE_LIMIT", "AUTH_INVALID", "NOT_FOUND"
    suggestion: str  # e.g., "Retry after 10 seconds" or "Check your API key"

class RateLimitError(BLTAPIError):  # 429 Too Many Requests
class AuthenticationError(BLTAPIError):  # 401 Unauthorized, 403 Forbidden
class NotFoundError(BLTAPIError):  # 404 Not Found

class BLTClient:
    """Async client to OWASP BLT API v1."""
    
    async def health_check(self) -> dict:
        """Verify BLT API reachable. Runs at server startup (non-blocking)."""
        # Calls /api/v1/stats/ endpoint
        # Returns: {"status": "ok", "endpoint": "...", "latency_ms": 123}
        # On failure: logs warning but continues (graceful degradation)
    
    async def _request(self, method, endpoint, **kwargs) -> dict:
        """Internal: Rate limit + retry + error handling."""
        # Rate limit: Check token bucket, wait if needed
        # Retry: On 429/50x, retry with exponential backoff
        # Error handling: Convert HTTP errors to BLTAPIError subclasses
        # Logging: Debug all requests, warning for transient errors
    
    async def get_issues(self, limit=50, offset=0, **filters) -> list:
        """List issues with pagination."""
    
    async def get_leaderboard(self, limit=10) -> list:
        """Top contributors by BACON tokens."""
    
    async def submit_issue(self, title, description, **fields) -> dict:
        """Create new bug report."""
    
    # ... 10 more methods
```

**Design Rationale**:
- **Structured errors**: Clients (Claude, agents) can read `error_code` and `suggestion` to decide next action without string parsing
- **Health check**: Detects auth/network issues early; non-blocking (logs warning, continues)
- **Rate limiting**: Prevents cascading failures; token-bucket gives predictable throughput
- **Retry logic**: Handles transient failures transparently; exponential backoff respects server load
- **Pagination**: Supports `limit` and `offset` parameters for scalable data fetching

---

### 2. Resources (`resources.py`)

**Responsibility**: Map read-only `blt://` URIs to BLT API calls; expose as MCP Resources.

**Resource URIs**:

```
blt://issues                    → GET /api/v1/issues/ (paginated)
blt://issues/{id}               → GET /api/v1/issues/{id}/ (single)
blt://issues?limit=10&label=xss → Filtering + pagination
blt://leaderboard               → GET /api/v1/leaderboard/
blt://contributors              → GET /api/v1/contributors/ (paginated)
blt://contributors/{username}   → GET /api/v1/contributors/{username}/
blt://projects                  → GET /api/v1/projects/
blt://projects/{id}             → GET /api/v1/projects/{id}/
blt://rewards                   → GET /api/v1/rewards/ (transaction history)
blt://stats                     → GET /api/v1/stats/ (platform metrics)
blt://hunts                     → GET /api/v1/hunts/ (tournaments)
blt://hunts/{id}                → GET /api/v1/hunts/{id}/
blt://ecosystem                 → Metadata about related BLT projects
blt://api-endpoints             → Reference documentation
```

**Key Functions**:

```python
def _parse_uri_params(uri: str) -> dict:
    """Extract limit, offset, label from query string."""
    # blt://issues?limit=10&offset=20 → {"limit": 10, "offset": 20}

def _error_response(error: BLTAPIError, uri: str) -> dict:
    """Convert BLTAPIError to client-friendly JSON."""
    # Returns: {"error": error_code, "message": "...", "suggestion": "...", "uri": uri}

async def get_resource(blt: BLTClient, uri: str) -> dict:
    """Dispatch URI to handler; wrap errors."""
    # 1. Parse URI
    # 2. Call handler (e.g., _issues_list)
    # 3. Wrap BLTAPIError in _error_response
    # 4. Return structured response

async def _issues_list(blt, uri):
    """Read-only list of issues (supports pagination)."""
    params = _parse_uri_params(uri)
    issues = await blt.get_issues(limit=params.get("limit"), offset=params.get("offset"))
    return {"uri": uri, "issues": issues, "count": len(issues), "timestamp": now()}

# ... similar handlers for leaderboard, contributors, etc.
```

**Design Rationale**:
- **URI-based routing**: Follows REST conventions; natural for clients (e.g., `blt://issues?limit=10`)
- **Pagination in URIs**: Avoids separate `?page=2` endpoint; clients control data loading
- **Error wrapping**: BLTAPIError → JSON response; prevents exception unwinding to client
- **Read-only**: Resources never modify state on BLT; safe for AI agents to retry on failure
- **Ecosystem metadata**: New resources (hunts, ecosystem, api-endpoints) bridge to BLT ecosystem projects

---

### 3. Tools (`tools.py`)

**Responsibility**: Expose state-modifying BLT actions as MCP Tools with validation and error handling.

**Tool Definitions**:

```python
def _tool(name: str, description: str, operation: str = "read", **kwargs):
    """Create Tool with operation annotation (read/destructive/idempotent)."""
    # read: Safe to retry; no side effects if called multiple times
    # destructive: Modifies state; callers should be careful with retries
    # idempotent: Safe to retry; same result if called multiple times with same args

TOOLS = {
    "submit_issue": _tool(
        name="submit_issue",
        description="Create a new bug report on BLT",
        operation="destructive",  # Creates state on BLT
        inputSchema={"type": "object", "properties": {
            "title": {"type": "string"},
            "description": {"type": "string"},
            "labels": {"type": "array"}
        }, "required": ["title", "description"]}
    ),
    
    "triage_issue": _tool(
        name="triage_issue",
        description="Assess severity of a reported bug",
        operation="read",  # No side effects
        inputSchema={"type": "object", "properties": {
            "issue_id": {"type": "integer"},
            "severity": {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH", "CRITICAL"]}
        }, "required": ["issue_id"]}
    ),
    
    # ... 9 more tools
}

async def execute_tool(blt: BLTClient, name: str, args: dict) -> dict:
    """Call tool handler; wrap errors."""
    try:
        handler = TOOL_HANDLERS[name]
        result = await handler(blt, args)
        return {"tool": name, "status": "success", "data": result}
    
    except BLTAPIError as e:
        # API error: return structured error with suggestion
        return {
            "tool": name,
            "status": "error",
            "error": e.error_code,
            "message": e.message,
            "suggestion": e.suggestion
        }
    
    except ValueError as e:
        # Validation error: schema mismatch or invalid argument
        return {
            "tool": name,
            "status": "error",
            "error": "VALIDATION_ERROR",
            "message": str(e),
            "suggestion": "Check tool schema and argument types"
        }
    
    except Exception as e:
        # Unexpected error: fail gracefully
        return {
            "tool": name,
            "status": "error",
            "error": "INTERNAL_ERROR",
            "message": str(e),
            "suggestion": "Contact support if issue persists"
        }
```

**11 Tools**:

| Tool | Operation | Purpose |
|------|-----------|---------|
| `submit_issue` | destructive | Create bug report |
| `update_issue_status` | destructive | Open/close/reject issue |
| `add_comment` | destructive | Comment on issue |
| `award_bacon` | destructive | Grant BACON tokens (admin-only) |
| `get_issues` | read | List issues (paginated) |
| `get_issue` | read | Single issue detail |
| `get_leaderboard` | read | Top contributors |
| `get_contributor` | read | Contributor profile |
| `search_issues` | read | Keyword search |
| `triage_issue` | read | Severity assessment |
| `get_platform_stats` | read | Aggregate metrics |

**Design Rationale**:
- **Operation annotations**: Clients know which tools are safe to retry (read), which should be called once (destructive)
- **Error wrapping**: Convert exceptions to structured JSON; preserve context for client decisions
- **JSON Schema validation**: Tools self-describe their arguments; clients can auto-complete
- **Idempotency IDs**: Destructive tools support optional `idempotency_key` to prevent duplicate actions

---

### 4. Prompts (`prompts.py`)

**Responsibility**: Provide AI task templates aligned to OWASP Top 10 and BLT domain.

**5 Prompts**:

```python
PROMPTS = {
    "triage_vulnerability": {
        "description": "Assess severity of a reported vulnerability",
        "arguments": [
            {"name": "issue_id", "description": "BLT issue ID", "required": True},
            {"name": "context", "description": "Additional context from reporter", "required": False}
        ],
        "template": """You are a security triage expert. Assess this bug report and provide:
1. Severity (CRITICAL / HIGH / MEDIUM / LOW)
2. OWASP Top 10 category
3. Impact assessment
4. Recommended fix timeline

Issue: [get_issue({issue_id})]
Context: {context}

Respond in JSON format with keys: severity, owasp_category, impact, fix_timeline_days
"""
    },
    
    "plan_remediation": {
        "description": "Generate step-by-step fix plan aligned to OWASP",
        "template": """You are a remediation specialist. For this vulnerability:
Issue: [get_issue({issue_id})]

Provide:
1. Root cause analysis
2. Step-by-step fix plan (prioritized)
3. Testing strategy
4. Deployment checklist

Respond in JSON format."""
    },
    
    # ... 3 more prompts
}
```

**Design Rationale**:
- **Domain context**: Prompts reference OWASP Top 10, CVSS scoring, BLT domain knowledge
- **Structured outputs**: Prompts request JSON responses for programmatic processing
- **Resource injection**: Prompts can reference resources: `[get_issue({issue_id})]` at evaluation time

---

### 5. Server (`server.py`)

**Responsibility**: Core MCP server; routes requests to resources/tools/prompts; manages transports.

**Key Methods**:

```python
async def health_check():
    """Verify BLT API reachable at startup."""
    # Calls blt.health_check() → returns latency or error
    # If error: logs WARNING but continues
    # If OK: logs INFO with latency

async def run_stdio():
    """Run server on stdio (Claude Desktop)."""
    # 1. Create BLTClient with API key
    # 2. Call health_check() (startup validation)
    # 3. Register Resources, Tools, Prompts
    # 4. Start MCP server on stdio
    # → JSON-RPC requests come via stdin, responses via stdout

async def run_http():
    """Run server on HTTP/SSE (web clients)."""
    # Uses Starlette to serve:
    # - POST /mcp → JSON-RPC requests
    # - GET /sse → Server-Sent Events stream
    # - GET /health → Health check endpoint
    # → Listens on 0.0.0.0:8080 (configurable)

@server.list_resources()
async def list_resources():
    """MCP method: return available resource URIs."""
    return [
        Resource(uri="blt://issues", name="Open Issues", mimeType="application/json"),
        Resource(uri="blt://leaderboard", name="BACON Leaderboard", mimeType="application/json"),
        # ... 10 more resources
    ]

@server.read_resource()
async def read_resource(uri: AnyUrl) -> str:
    """MCP method: fetch resource data by URI."""
    # 1. Check auth (API key in header)
    # 2. Call resources.get_resource(blt, uri)
    # 3. Return JSON string

@server.list_tools()
async def list_tools():
    """MCP method: describe available tools."""
    return list(tools.TOOLS.values())

@server.call_tool()
async def call_tool(name: str, arguments: dict):
    """MCP method: execute tool."""
    # 1. Check auth
    # 2. Call tools.execute_tool(blt, name, arguments)
    # 3. Return structured result

@server.list_prompts()
async def list_prompts():
    """MCP method: list available prompts."""
    return list(prompts.PROMPTS.values())

@server.get_prompt()
async def get_prompt(name: str, arguments: dict = None):
    """MCP method: render prompt template."""
    # Inject resource data into template: [get_issue({issue_id})]
    # Return: "You are a security triage expert. Issue #123: ..."
```

**Design Rationale**:
- **Health check at startup**: Detects auth/network issues before accepting requests
- **Multiple transports**: stdio for Claude Desktop, HTTP for web/SaaS platforms
- **Auth per request**: Each MCP method checks API key in header
- **Async/await**: All operations non-blocking; handles concurrent requests
- **Error propagation**: BLTAPIError flows through to client with suggestions

---

### 6. Authentication (`auth.py`)

**Responsibility**: Validate API keys (hashed) and OAuth tokens.

**Key Functions**:

```python
def hash_api_key(raw_key: str) -> str:
    """Hash API key for storage (bcrypt or argon2)."""
    # Never store plaintext keys

def verify_api_key(raw_key: str, hashed_key: str) -> bool:
    """Verify raw key against hashed."""

def validate_oauth_token(token: str) -> dict:
    """Introspect OAuth token with BLT auth server."""
    # POST to BLT /oauth/validate with Bearer token
    # Returns: {"user_id": 123, "scope": ["read", "write"], "expires_at": "..."}

def extract_bearer_token(authorization_header: str) -> str:
    """Extract token from Authorization: Bearer ..."""

async def require_auth(request: Request) -> dict:
    """Middleware: validate auth on each request."""
    # Check Authorization header
    # If API key: hash and compare
    # If OAuth: introspect token
    # Raise 401/403 if invalid
```

**Design Rationale**:
- **Never plaintext keys**: API keys hashed in config; raw key sent only once
- **OAuth introspection**: For long-lived tokens; validate on each request
- **Scope-aware**: Tools check if user has "write" scope before allowing state modifications
- **Consistent failure**: All auth errors return 401/403; no information leakage

---

## Design Decisions Explained

### Decision 1: Pagination via URI Query Parameters

**Option A (chosen)**: `blt://issues?limit=10&offset=20`
**Option B (rejected)**: Separate endpoint like `blt://issues/page/2`

**Rationale**:
- Clients control data loading explicitly
- Natural REST convention
- Single URI per resource type (easier resource listing)
- MCP clients can parse query params without special knowledge

---

### Decision 2: Structured Errors with `error_code` + `suggestion`

**Option A (chosen)**:
```json
{
  "error": "RATE_LIMIT",
  "message": "429 Too Many Requests",
  "suggestion": "Retry after 10 seconds or reduce batch size"
}
```

**Option B (rejected)**: Raw HTTP status + exception message

**Rationale**:
- AI agents can read `error_code` to branch logic without string parsing
- `suggestion` field enables autonomous error recovery
- Consistent structure across all errors (API, validation, runtime)

---

### Decision 3: Health Check at Startup (Non-Blocking)

**Option A (chosen)**: Call `health_check()` on server startup; log result; continue if failed

**Option B (rejected)**: Require health check to pass; fail startup if BLT unreachable

**Rationale**:
- BLT API might be temporarily down during deployment
- Health check is read-only; doesn't risk lost data
- Logging warning (non-blocking failure) gives operators visibility
- Graceful degradation: if BLT unreachable later, tool calls will fail with clear error

---

### Decision 4: Operation Annotations on Tools

**Why tools have metadata like `"operation": "read"`, `"operation": "destructive"`**:

1. **Destructive tools** (submit_issue, award_bacon)
   - Cannot be safely retried
   - Clients should include `idempotency_key` to prevent duplicates
   - Agent frameworks can decide to call synchronously (await confirmation before retry)

2. **Read tools** (get_issues, get_leaderboard)
   - Safe to retry; no side effects
   - Agent frameworks can batch requests
   - Can be called speculatively

**Design**: Tool schema includes `"operation": "read" | "destructive" | "idempotent"` so clients adapt behavior automatically.

---

### Decision 5: MCP Resources (Read-Only) vs Tools (State-Modifying)

**MCP Protocol Design**:
- **Resources (`blt://` URIs)**: Read-only snapshots of data. Clients fetch with `read_resource(uri)`.
- **Tools (named actions)**: State-modifying operations. Clients invoke with `call_tool(name, args)`.
- **Prompts**: Task templates referencing resources and tools.

**Why separate?**
- Clients can discover read-only data (no auth risk) vs dangerous operations (high auth risk)
- Prompts can safely reference resources in templates; tools only invoked on user approval
- Agent frameworks prioritize read operations first; ask for confirmation on destructive ops

**Example**:
```
User: "Suggest a fix for issue #123"

Agent flow:
1. read_resource(uri="blt://issues/123")  ← Safe, fetch data
2. get_prompt("plan_remediation")         ← Get template
3. Render template with issue data        ← Combine
4. Return to user

vs.

User: "Award 500 BACON to user @alice"

Agent flow:
1. Ask user: "Ready to award 500 BACON to alice?" (confirmation)
2. call_tool("award_bacon", {"username": "alice", "amount": 500})  ← Destructive, needs approval
3. Return result
```

---

## Scalability Considerations

### Rate Limiting Strategy

**Token-Bucket Algorithm**:
- Bucket capacity: 60 tokens
- Refill rate: 1 token per second (60 req/min)
- Burst allowance: Up to 10 requests in a second (within bucket size)

**Why token-bucket?**
- Predictable throughput
- Handles bursts gracefully
- Simpler than leaky-bucket or sliding-window

**Backoff Strategy**:
- On 429 (rate limit): Wait `Retry-After` header (server-specified) or exponential backoff
- Exponential backoff: 1s, 2s, 4s, 8s (cap at 8s)
- Max retries: 3

---

### Connection Pooling

**httpx Configuration**:
```python
limits = httpx.Limits(max_connections=20, max_keepalive_connections=10)
timeout = httpx.Timeout(5.0, pool=10.0)  # 5s request body, 10s pool acquisition
```

**Why?**
- Reuse TCP connections across requests
- Avoid "connection reset" errors
- Handle concurrent tool calls without exhausting sockets

---

### Pagination for Large Datasets

**Example**: 100,000 contributors on BLT platform

**Inefficient approach**: Fetch all at once
```python
all_contributors = await blt.get_contributors()  # Returns 100k objects
```

**Efficient approach**: Paginate
```python
page1 = await blt.get_contributors(limit=100, offset=0)     # 100 objects
page2 = await blt.get_contributors(limit=100, offset=100)   # 100 objects
# Client decides when to fetch page 2 (data-driven loading)
```

**Design**: Resource URIs support `?limit=N&offset=M` so agents fetch only needed data.

---

## Security Considerations

### 1. API Key Management

**Storage**:
- API keys hashed in environment (`.env` file)
- Never logged or returned to clients
- Rotated periodically (Deployment.md covers rotation)

**Transmission**:
- Only over HTTPS (not HTTP)
- Sent as `Authorization: Bearer ...` header (standard HTTP)
- CloudRun/Heroku handle TLS termination

### 2. Error Context Leakage

**Risk**: Detailed error messages expose internal API structure
```
// Bad: leaks fact that /api/v1/hunts exists
"message": "404: GET https://www.bugheist.com/api/v1/hunts/ returned 404"

// Good: generic message, specific error_code
"error": "NOT_FOUND",
"message": "Hunt not found",
"suggestion": "Check hunt ID exists and you have access"
```

**Design**: Error responses hide internal endpoints; expose only `error_code` and suggestion.

### 3. SQL Injection Prevention

**We don't generate SQL** — we call REST endpoints, which run Django ORM internally.

To avoid SQL injection in tool arguments (if we ever query directly):
```python
# Bad: f-string in query
await blt._request("GET", f"/api/v1/issues/?label={user_input}")

# Good: parameterized request
await blt._request("GET", "/api/v1/issues/", params={"label": user_input})
# httpx handles URL encoding automatically
```

### 4. CORS & Origin Validation

**For HTTP/SSE transport**:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://claude.ai", os.getenv("ALLOWED_ORIGINS")],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"]
)
```

---

## Testing Strategy

### Unit Tests

**Scope**: Isolated functions (no network calls)

```python
def test_parse_uri_params():
    result = _parse_uri_params("blt://issues?limit=10&offset=20")
    assert result == {"limit": 10, "offset": 20}

def test_hash_api_key():
    hashed = hash_api_key("secret_key_123")
    assert hashed != "secret_key_123"  # Not plaintext
    assert verify_api_key("secret_key_123", hashed)
```

### Integration Tests

**Scope**: Resource/tool handlers with mocked BLT client

```python
@pytest.mark.asyncio
async def test_get_issues_resource():
    mock_blt = AsyncMock()
    mock_blt.get_issues.return_value = [{"id": 1, "title": "XSS"}]
    
    result = await get_resource(mock_blt, "blt://issues?limit=1")
    
    assert result["issues"][0]["id"] == 1
    mock_blt.get_issues.assert_called_with(limit=1, offset=0)
```

### End-to-End Tests

**Scope**: Full MCP server with real (or containerized mock) BLT API

```python
@pytest.mark.asyncio
async def test_submit_and_triage_workflow():
    # 1. Connect to real BLT API (or mock Docker container)
    client = await BLTClient(api_key="test_key", auth_token="test_token")
    
    # 2. Submit issue
    result = await tools.execute_tool(client, "submit_issue", {
        "title": "Test XSS",
        "description": "Found in /comments"
    })
    assert result["status"] == "success"
    issue_id = result["data"]["id"]
    
    # 3. Triage it
    result = await tools.execute_tool(client, "triage_issue", {
        "issue_id": issue_id,
        "severity": "HIGH"
    })
    assert result["status"] == "success"
```

---

## Monitoring & Observability

### Structured Logging

**All requests logged** from blt_client:
```python
logger.info("BLT API request", extra={
    "method": "GET",
    "endpoint": "/api/v1/issues/",
    "status": 200,
    "latency_ms": 250,
    "pagination": {"limit": 10, "offset": 0}
})

logger.warning("Rate limit hit", extra={
    "retry_after_seconds": 10,
    "current_window_requests": 60
})
```

### Health Check Endpoint

```
GET /health
→ {"status": "ok", "endpoint": "https://www.bugheist.com", "latency_ms": 123}
```

**Used by**: Kubernetes liveness probes, Heroku health checks, monitoring systems.

### Metrics to Track

1. **Latency**: P50, P95, P99 response times
2. **Error rate**: By error_code (RATE_LIMIT, AUTH_EXPIRED, NOT_FOUND, etc.)
3. **Tool usage**: Which tools called most frequently
4. **Resource popularity**: Which URIs accessed most

---

## Future Extensions

### 1. Webhook Integration

Allow BLT to push notifications instead of polling resources:

```
Tool: register_webhook(url="https://my-agent.com/blt-webhook", events=["issue.created", "issue.triaged"])
BLT → POST https://my-agent.com/blt-webhook {"event": "issue.created", "issue_id": 123, ...}
```

### 2. Batch Operations

Multiple operations in single MCP call:

```
call_tool("batch_submit_issues", {
  "issues": [
    {"title": "Bug 1", "description": "..."},
    {"title": "Bug 2", "description": "..."}
  ]
})
→ [{"id": 100, "status": "success"}, {"id": 101, "status": "success"}]
```

### 3. Streaming Resources

For very large datasets, stream resource data:

```
read_resource(uri="blt://issues/all/stream")
→ Server-Sent Events stream: {"id": 1, ...}\n{"id": 2, ...}\n...
```

### 4. Custom Ranking/Filtering

Tool to create saved searches:

```
call_tool("create_search", {
  "name": "critical_xss",
  "filter": {"label": "xss", "severity": "CRITICAL"},
  "auto_triage": true
})
→ Saved search ID: "search_abc123"

read_resource(uri="blt://search/abc123")
→ Returns auto-triaged XSS issues
```

### 5. Integration with OWASP Projects

Once [BLT-OWASP-Projects](https://github.com/OWASP-BLT/BLT-OWASP-Projects) repo is live:

```
read_resource(uri="blt://owasp-projects")
→ List of all OWASP projects with BLT integration

read_resource(uri="blt://owasp-projects/juice_shop/issues")
→ Issues specific to OWASP Juice Shop
```

---

## Conclusion

BLT-MCP demonstrates how to build a production-ready MCP server by:

1. **Real API integration**: Talking to actual OWASP BLT endpoints (not mocks)
2. **Resilience patterns**: Rate limiting, retries, structured errors
3. **Clean architecture**: Separated concerns (client, protocol, API layers)
4. **Security first**: Hashed keys, error sanitization, scope-aware tools
5. **Ecosystem awareness**: Linked to 5+ related BLT projects
6. **Agent-friendly**: Operation annotations, pagination, error suggestions

This foundation is ready for production use and serves as a template for
integrating other OWASP projects into Claude, VS Code, and custom agent frameworks.

---

**References**:
- [MCP Protocol Spec](https://modelcontextprotocol.io)
- [OWASP BLT GitHub](https://github.com/OWASP-BLT/BLT) (API docs, database schema)
- [Postman Collection](https://www.postman.com/owasp-blt/) (API endpoints)
- [INTEGRATIONS.md](INTEGRATIONS.md) (Ecosystem projects)
- [DEPLOYMENT.md](DEPLOYMENT.md) (Production setup)
