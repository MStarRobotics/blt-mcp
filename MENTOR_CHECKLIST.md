# BLT-MCP Mentor Evaluation Checklist

**Project**: BLT-MCP (Model Context Protocol Server for OWASP BLT)  
**Submitter**: Sourav Rajak  
**Deadline**: March 31, 18:00 UTC  
**Repository**: https://github.com/MStarRobotics/blt-mcp

---

## Overview

This checklist helps mentors evaluate whether BLT-MCP meets OWASP GSoC 2026 expectations for:
- ✅ MCP specification understanding and implementation
- ✅ Real API integration (not mocks)
- ✅ Production-ready patterns (rate limiting, retries, error handling)
- ✅ Security best practices
- ✅ Ecosystem awareness
- ✅ Code quality and testing
- ✅ Documentation and usability

**Time to evaluate**: 30-45 minutes  
**Effort to verify**: Follow "Quick Test" sections for fast validation

---

## Section 1: MCP Specification Compliance ⭐

### 1.1 Protocol Implementation
- [ ] **Server implements JSON-RPC 2.0**
  - Quick test: `blt-mcp` starts and logs startup message with JSON-RPC version
  - Verify: Check `server.py` and test with `echo '{"jsonrpc":"2.0","method":"initialize"}' | blt-mcp`

- [ ] **Supports Multiple Transports**
  - [ ] stdio (for Claude Desktop) — `blt-mcp` on command line
  - [ ] HTTP/SSE (for web) — `MCP_TRANSPORT=http blt-mcp` → listens on port 8080
  - Quick test: `curl http://localhost:8080/health` returns `{"status": "ok"}`

- [ ] **Protocol Negotiation Works**
  - [ ] Initialize request succeeds with capabilities
  - [ ] Server returns protocol_version, capabilities, instructions
  - Quick test: Check logs or read `server.py` initialize() method

### 1.2 Resources (Read-Only URIs)
- [ ] **Resources Listed Correctly**
  - [ ] `@server.list_resources()` returns ≥10 resources
  - [ ] Each resource has: uri, name, mimeType, description
  - Expected URIs: `blt://issues`, `blt://leaderboard`, `blt://contributors`, `blt://projects`, `blt://rewards`, `blt://stats`, `blt://hunts`, `blt://ecosystem`, `blt://api-endpoints`
  - Quick test: Look at `server.py` lines ~180-200 for `list_resources()`

- [ ] **Resource Content Fetching**
  - [ ] `@server.read_resource(uri)` works for each URI
  - [ ] Returns structured JSON (not raw text)
  - [ ] Pagination works: `blt://issues?limit=10&offset=20` returns limited results
  - Quick test: Look at `resources.py` for handlers and test one:
    - `read_resource(uri="blt://issues?limit=3")`
    - Should return JSON with ~3 issues

- [ ] **Error Handling in Resources**
  - [ ] Invalid URI returns 404 with error_code + suggestion
  - [ ] Auth failure returns 401/403 with clear message
  - Quick test: `read_resource(uri="blt://invalid")` → check error structure

### 1.3 Tools (State-Modifying Actions)
- [ ] **Tools Listed with Schemas**
  - [ ] `@server.list_tools()` returns 11 tools
  - [ ] Each tool has: name, description, inputSchema (JSON Schema)
  - Expected tools: submit_issue, update_issue_status, add_comment, award_bacon, get_issues, get_issue, get_leaderboard, get_contributor, search_issues, triage_issue, get_platform_stats
  - Quick test: Look at `tools.py` for `TOOLS` dict

- [ ] **Tool Invocation**
  - [ ] `@server.call_tool(name, arguments)` executes successfully for read-only tools
  - [ ] Validates inputSchema (rejects missing required args)
  - [ ] Returns consistent response format: `{"tool": "...", "status": "success"|"error", "data": ...}`
  - Quick test: Call `get_issues` (read tool) — should succeed
  - Try `submit_issue` without title — should reject with validation error

- [ ] **Operation Annotations**
  - [ ] Tools marked with operation: "read" (safe to retry) or "destructive" (needs care)
  - [ ] Read operations: get_*, search_*, triage_issue (7 total)
  - [ ] Destructive operations: submit_*, update_*, add_comment, award_bacon (4 total)
  - Quick test: Check `tools.py` lines ~50-100 for `_tool()` helper

### 1.4 Prompts (AI Task Templates)
- [ ] **Prompts Listed**
  - [ ] `@server.list_prompts()` returns ≥5 prompts
  - [ ] Prompts reference OWASP/security domain knowledge
  - Expected: triage_vulnerability, plan_remediation, review_contribution, generate_security_report, onboard_contributor
  - Quick test: Check `prompts.py` for `PROMPTS` dict

- [ ] **Prompt Rendering**
  - [ ] `@server.get_prompt(name, arguments)` injects resource data into template
  - [ ] Example: `get_prompt("triage_vulnerability", {"issue_id": 123})` returns text with issue #123 context
  - Quick test: Look at `prompts.py` to see prompt content

---

## Section 2: Real API Integration ⭐⭐

### 2.1 BLT Client Implementation
- [ ] **Async HTTP Client**
  - [ ] Uses `httpx` for async requests
  - [ ] Connects to real `https://www.bugheist.com/api/v1/` (not mock)
  - [ ] Supports connection pooling and keep-alive
  - Quick test: Check `blt_client.py` imports and `__init__`

- [ ] **Health Check System**
  - [ ] `async def health_check()` exists in BLTClient
  - [ ] Calls actual API endpoint at startup (e.g., `/api/v1/stats/`)
  - [ ] Returns `{"status": "ok", "endpoint": "...", "latency_ms": N}`
  - [ ] Non-blocking: logs warning if BLT unreachable but continues
  - Quick test: Read `blt_client.py` lines ~80-120, run `blt-mcp` and check logs

- [ ] **Authentication**
  - [ ] Sends API key in `Authorization: Bearer ...` header
  - [ ] Supports OAuth token introspection
  - [ ] Validates tokens on each request
  - Quick test: Check `blt_client.py` `_request()` method and `auth.py`

### 2.2 Error Hierarchy
- [ ] **Structured Error Classes**
  - [ ] `BLTAPIError` base class with: error_code, message, http_status, context, suggestion
  - [ ] Subclasses: `RateLimitError`, `AuthenticationError`, `NotFoundError`
  - Quick test: Look at `blt_client.py` lines ~1-40

- [ ] **Error Context for Agents**
  - [ ] Each error includes `suggestion` field (e.g., "Retry after 10 seconds")
  - [ ] Example: 429 → error_code: "RATE_LIMIT", suggestion: "Reduce batch size"
  - Quick test: Trigger rate limit or 404 and check error JSON

### 2.3 Resilience Patterns
- [ ] **Rate Limiting**
  - [ ] Token-bucket algorithm (60 req/min = 1 req/sec)
  - [ ] Burst allowance (up to 10 requests/second)
  - Quick test: Read `blt_client.py` for `_rate_limiter` or similar

- [ ] **Retry Logic**
  - [ ] Exponential backoff on transient failures (429, 50x)
  - [ ] Max 3 retries with delays: 1s, 2s, 4s, 8s (capped)
  - [ ] Respects `Retry-After` header from API
  - Quick test: Check `_request()` method in `blt_client.py`

- [ ] **Pagination Support**
  - [ ] `get_issues(limit=N, offset=M)` and `get_leaderboard(limit=N)`
  - [ ] URI query params: `blt://issues?limit=10&offset=20`
  - Quick test: Call `get_issues(limit=5, offset=10)` and check result count

### 2.4 Real Endpoint Integration
- [ ] **Core Endpoints Implemented**
  - [ ] `GET /issues/` — list issues
  - [ ] `GET /issues/{id}/` — single issue
  - [ ] `GET /leaderboard/` — top contributors
  - [ ] `GET /contributors/` — all contributors
  - [ ] `POST /issues/` — submit issue
  - [ ] `PATCH /issues/{id}/` — update status
  - [ ] `GET /hunts/` — tournaments (new resource)
  - Quick test: Check `blt_client.py` for methods like `async def get_issues()`, `async def get_hunts()`

- [ ] **Hunts & Ecosystem Resources**
  - [ ] New resource: `blt://hunts` — bug bounty tournaments
  - [ ] New resource: `blt://ecosystem` — related projects (Rewards, CLI, Flutter, Monitor)
  - [ ] New resource: `blt://api-endpoints` — API reference
  - Quick test: Read `resources.py` for `_hunt_detail()`, `_ecosystem()` handlers

---

## Section 3: Production Patterns ⭐⭐⭐

### 3.1 Error Handling
- [ ] **Comprehensive Try/Except Coverage**
  - [ ] All tool executions wrapped in try/except
  - [ ] Catches: BLTAPIError, ValueError (validation), Exception (unexpected)
  - [ ] Returns structured error JSON (never throws raw exceptions)
  - Quick test: Look at `tools.py` `execute_tool()` method (~100 lines)

- [ ] **Resource Error Handling**
  - [ ] Converts BLTAPIError to client-friendly JSON
  - [ ] Includes error_code, message, suggestion
  - [ ] Never exposes internal stack traces to client
  - Quick test: Check `resources.py` `_error_response()` function

### 3.2 Logging
- [ ] **Structured Logging Throughout**
  - [ ] All API requests logged (method, endpoint, status, latency)
  - [ ] Rate limit events logged
  - [ ] Auth failures logged (without exposing keys)
  - Quick test: Run `blt-mcp` and observe console output

- [ ] **Log Levels**
  - [ ] DEBUG: Request/response details
  - [ ] INFO: Startup, health check OK, successful tool calls
  - [ ] WARNING: Rate limits, transient errors, retries
  - [ ] ERROR: Auth failures, hard errors

### 3.3 Async/Concurrency
- [ ] **Non-Blocking Operations**
  - [ ] All functions using `async def` pattern
  - [ ] No synchronous blocking calls (e.g., requests library instead of httpx)
  - [ ] Can handle multiple concurrent MCP calls
  - Quick test: Check function signatures in `blt_client.py`, `resources.py`, `tools.py`

- [ ] **Connection Pooling**
  - [ ] httpx client with configured pool limits
  - [ ] Reuses TCP connections across requests
  - Quick test: Check `blt_client.py` for `Limits()` and `Timeout()` config

### 3.4 API Key Security
- [ ] **No Key Leakage**
  - [ ] API key never logged or returned in responses
  - [ ] Sent only as `Authorization: Bearer ...` header
  - [ ] Stored hashed in environment (not plaintext)
  - Quick test: Run with debug logging and search for API key in logs

- [ ] **Key Validation**
  - [ ] Every MCP request checks API key in Authorization header
  - [ ] Rejects requests without valid key (returns 401)
  - Quick test: Try reading resource without Authorization header — should fail

---

## Section 4: Ecosystem Integration ⭐⭐

### 4.1 Related Projects Documented
- [ ] **INTEGRATIONS.md Exists**
  - [ ] File exists in root directory
  - [ ] ~350+ lines of content
  - [ ] Maps each resource to related BLT projects

- [ ] **Resources → Projects Mapping**
  - [ ] blt://issues → BLT main repo (bug reports, tracking)
  - [ ] blt://leaderboard → BLT Rewards project (BACON token system)
  - [ ] blt://hunts → BLT main (tournaments/events)
  - [ ] blt://ecosystem → overview of all 5+ projects
  - Quick test: Read `INTEGRATIONS.md` table section

- [ ] **5+ Ecosystem Projects Mentioned**
  - [ ] BLT main (GitHub: OWASP-BLT/BLT)
  - [ ] BLT Rewards (GitHub: OWASP-BLT/BLT-Rewards)
  - [ ] BLT CLI (GitHub: OWASP-BLT/BLT-CLI)
  - [ ] BLT Flutter (GitHub: OWASP-BLT/BLT-Flutter)
  - [ ] OWASP Projects (GitHub: OWASP-BLT/BLT-OWASP-Projects)
  - [ ] (Optional) BLT Monitor (GitHub: OWASP-BLT/BLT-Monitor)
  - Quick test: Check `INTEGRATIONS.md` for project names and links

- [ ] **Future Integrations Outlined**
  - [ ] OWASP Projects integration (when repo is public)
  - [ ] Domain monitoring integration
  - [ ] CLI backend integration
  - Quick test: Read "Future Integrations" section in `INTEGRATIONS.md`

### 4.2 Tools → API Endpoints Mapping
- [ ] **INTEGRATIONS.md Tools Table**
  - [ ] Lists all 11 tools
  - [ ] Maps each to BLT API endpoint (e.g., submit_issue → POST /issues/)
  - [ ] Specifies operation type (read/destructive) and auth level
  - Quick test: Check tools table in `INTEGRATIONS.md`

### 4.3 Authentication Mapping
- [ ] **Environment Variables Documented**
  - [ ] BLT_API_KEY — API key to bugheist.com/api/v1/
  - [ ] BLT_BASE_URL — Base URL (default: https://www.bugheist.com)
  - [ ] MCP_API_KEYS — Comma-separated list of valid MCP client keys for auth
  - Quick test: Read `.env.example` and `INTEGRATIONS.md` auth section

---

## Section 5: Documentation & Usability ⭐⭐

### 5.1 README
- [ ] **Quick Start Works**
  - [ ] Git clone works
  - [ ] `pip install -e ".[dev]"` installs dependencies
  - [ ] `.env.example` provided with example values
  - [ ] `blt-mcp` command runs (or `python -m blt_mcp`)
  - Quick test: Follow README steps 1-4

- [ ] **Real-World Examples**
  - [ ] 5+ Claude Desktop prompt examples
  - [ ] Shows what Claude will do (step-by-step)
  - [ ] Shows expected output
  - Examples should include:
    - Triage security issues
    - Submit and track bug
    - Generate security report
    - Award BACON tokens
    - Monitor OWASP projects
  - Quick test: Read "Real-World Usage Examples" section in README

- [ ] **Architecture Diagram**
  - [ ] Visual diagram showing Claude → MCP Server → BLT API
  - [ ] Shows transports (stdio, HTTP/SSE)
  - [ ] Shows key components (resources, tools, prompts)
  - Quick test: Look for ASCII art or diagram in README

- [ ] **Connect to Claude Desktop Instructions**
  - [ ] Exact `claude_desktop_config.json` snippet provided
  - [ ] Environment variables clear
  - [ ] Copy-paste ready
  - Quick test: Try connecting to Claude Desktop with provided config

### 5.2 ARCHITECTURE.md
- [ ] **File Exists and Complete**
  - [ ] ~1000+ lines of content
  - [ ] Explains design decisions and rationale
  - [ ] Covers all layers (client, protocol, API)

- [ ] **Core Design Decisions Explained**
  - [ ] Why pagination in URIs (not separate endpoints)
  - [ ] Why structured errors with error_code + suggestion
  - [ ] Why health check at startup (non-blocking)
  - [ ] Why operation annotations on tools
  - [ ] Why Resources vs Tools separation
  - Quick test: Read ARCHITECTURE.md sections 1-5

- [ ] **Scalability Strategies Documented**
  - [ ] Rate limiting explanation (token-bucket)
  - [ ] Connection pooling configuration
  - [ ] Pagination for large datasets
  - Quick test: Read "Scalability Considerations" section

- [ ] **Security Best Practices**
  - [ ] API key management (hashed, never logged)
  - [ ] Error context leakage prevention
  - [ ] OAuth token validation
  - [ ] CORS configuration (for HTTP transport)
  - Quick test: Read "Security Considerations" section

- [ ] **Testing Strategy**
  - [ ] Unit tests (isolated functions)
  - [ ] Integration tests (mocked BLT client)
  - [ ] End-to-end tests (with real API)
  - Quick test: Read "Testing Strategy" section

### 5.3 DEPLOYMENT.md
- [ ] **File Exists and Complete**
  - [ ] ~400+ lines of content
  - [ ] Multiple deployment options

- [ ] **Local Development**
  - [ ] pip install steps
  - [ ] Environment configuration
  - [ ] Health check verification
  - Quick test: Follow local dev steps

- [ ] **Docker Deployment**
  - [ ] Dockerfile provided
  - [ ] `docker build` and `docker run` commands
  - [ ] Environment variables passed correctly
  - Quick test: Check Dockerfile exists and is sensible

- [ ] **Cloud Deployments**
  - [ ] Heroku walkthrough (full steps)
  - [ ] Railway walkthrough (full steps)
  - [ ] Google Cloud Run walkthrough (full steps)
  - [ ] AWS Lambda mentioned (future)
  - Quick test: Read cloud deployment sections

- [ ] **Environment Variables Reference**
  - [ ] 8+ variables documented with examples
  - [ ] BLT_API_KEY, MCP_API_KEYS, BLT_BASE_URL, MCP_TRANSPORT, etc.
  - [ ] Defaults provided where applicable
  - Quick test: Check env vars table

- [ ] **Monitoring & Health Checks**
  - [ ] Health check endpoint (`/health`) explained
  - [ ] How to verify with `curl http://localhost:8080/health`
  - [ ] What to log and why
  - Quick test: Check monitoring section

- [ ] **Troubleshooting**
  - [ ] Common errors with solutions
  - [ ] Examples: "429 Rate Limit", "401 Auth Failed", "Network Timeout"
  - [ ] Debug tips (enable debug logging, check environment, etc.)
  - Quick test: Read troubleshooting table

### 5.4 INTEGRATIONS.md
- [ ] **Comprehensive Resource/Tool Maps**
  - [ ] Resources table: 12+ URIs mapped to projects
  - [ ] Tools table: 11 tools mapped to endpoints
  - [ ] Prompts table: 5 prompts with BLT domain context
  - Quick test: Check all 3 tables in INTEGRATIONS.md

- [ ] **Workflow Examples**
  - [ ] Sample prompts for Claude showing "try this"
  - [ ] Expected outputs sketched
  - Quick test: Read "Example Workflows" section

---

## Section 6: Code Quality ⭐⭐⭐

### 6.1 Testing Coverage
- [ ] **Test Suite Exists**
  - [ ] `pytest` installed and configured
  - [ ] `tests/` directory with test files
  - [ ] At least 10+ test files or >50 test functions
  - Quick test: Run `pytest tests/ -v`

- [ ] **Coverage Metrics**
  - [ ] `coverage >70%` across codebase
  - [ ] Run `pytest --cov=blt_mcp --cov-report=term-missing` to verify
  - [ ] All public functions tested
  - [ ] Error paths tested (e.g., 404, 429, 401)
  - Quick test: Check coverage output

- [ ] **Test Types**
  - [ ] Unit tests: Isolated functions (parse_uri_params, hash_key, etc.)
  - [ ] Integration tests: Resource/tool handlers with mocked client
  - [ ] End-to-end tests: Full workflow (submit issue → triage → award)
  - Quick test: Look at test files and identify test types

### 6.2 Code Style
- [ ] **Linting Passes**
  - [ ] `ruff check .` passes (Python linter)
  - [ ] No PEP 8 violations
  - [ ] Imports sorted (isort)
  - Quick test: Run linter from CI/CD script

- [ ] **Type Hints**
  - [ ] Function signatures have type hints (e.g., `async def get_issues(...) -> list[dict]`)
  - [ ] Return types documented
  - [ ] Argument types specified
  - Quick test: Check `tools.py` and `resources.py` for type hints

- [ ] **Docstrings**
  - [ ] All public functions have docstrings
  - [ ] Docstrings explain purpose, args, return value
  - [ ] Example docstring:
    ```python
    async def get_issues(self, limit: int = 50, offset: int = 0) -> list[dict]:
        """List issues from BLT API with pagination.
        
        Args:
            limit: Max issues to return (default 50)
            offset: Starting position for pagination (default 0)
        
        Returns:
            List of issue dicts with keys: id, title, description, severity, status
        
        Raises:
            RateLimitError: If API rate limit exceeded
            AuthenticationError: If API key invalid or expired
        """
    ```
  - Quick test: Sample docstrings from `blt_client.py`

### 6.3 CI/CD Pipeline
- [ ] **GitHub Actions Workflow**
  - [ ] `.github/workflows/ci.yml` exists
  - [ ] Runs on: ruff (lint), mypy (type-check), pytest (test)
  - [ ] Coverage check: Fails if <70%
  - [ ] Builds Docker image
  - Quick test: Check `.github/workflows/ci.yml`

- [ ] **All Checks Pass**
  - [ ] Recent commits have green checkmarks (✅)
  - [ ] No failing checks in last 5 commits
  - [ ] Coverage maintained ≥70%
  - Quick test: Look at GitHub Actions tab or CI output

---

## Section 7: Bonus Features & Polish ⭐

### 7.1 Enhanced Resources
- [ ] **New Resources Beyond Minimum**
  - [ ] blt://hunts — Bug bounty tournaments
  - [ ] blt://hunts/{id} — Single hunt detail
  - [ ] blt://ecosystem — Related BLT projects
  - [ ] blt://api-endpoints — API reference

### 7.2 Error UX
- [ ] **Helpful Error Messages**
  - [ ] Example (rate limit): "You've hit the API rate limit (60 req/min). Retry after 10 seconds or reduce batch size."
  - [ ] Example (auth): "API key not found. Check your BLT_API_KEY environment variable."
  - [ ] Example (not found): "Hunt not found. Check hunt ID and verify you have access."
  - Quick test: Trigger various errors and read messages

### 7.3 Mentor Experience
- [ ] **MENTOR_CHECKLIST.md Provided**
  - [ ] File exists (this file)
  - [ ] Guides mentor through evaluation
  - [ ] Quick-test sections provided
  - [ ] Clear pass/fail criteria

- [ ] **Quick-Start Works**
  - [ ] Mentors can get working prototype in <10 minutes
  - [ ] All env vars documented
  - [ ] Docker example provided
  - [ ] Claude Desktop integration straightforward

### 7.4 Git Repository
- [ ] **Clean History**
  - [ ] Meaningful commit messages
  - [ ] Commits are atomic (one feature per commit)
  - [ ] No accidental credentials in history
  - [ ] README visible in main branch

- [ ] **Responsive Maintainer**
  - [ ] Contact info in README (email, GitHub issues)
  - [ ] Expected response time for questions

---

## Section 8: Mentor Sign-Off ✅

### Evaluation Scores

**Rate each section on a 1-5 scale (5 = exceeds expectations, 1 = needs work)**

| Section | Score | Notes |
|---------|-------|-------|
| MCP Specification Compliance | _/5 | |
| Real API Integration | _/5 | |
| Production Patterns | _/5 | |
| Ecosystem Integration | _/5 | |
| Documentation & Usability | _/5 | |
| Code Quality | _/5 | |
| Bonus Features & Polish | _/5 | |
| **Overall Average** | **_/5** | |

### Final Assessment

**Overall Recommendation** (check one):
- [ ] ⭐⭐⭐ **EXCELLENT** — Exceeds GSoC expectations; ready for production
- [ ] ⭐⭐ **GOOD** — Meets GSoC requirements; minor improvements possible
- [ ] ⭐ **ADEQUATE** — Meets baseline; needs more work before GSoC submission
- [ ] ❌ **NEEDS WORK** — Missing key components; recommend resubmission

**Feedback for Submitter**:
```
[Mentor notes: What did the submitter do well? Where can they improve?]

Strengths:
- 

Areas for Improvement:
- 

Questions or Clarifications:
- 
```

**Mentor Name**: _________________  
**Date**: _________________  
**Signature**: _________________

---

## Appendix A: Quick 45-Minute Evaluation Guide

**If you only have 45 minutes, follow this abbreviated path:**

### 5 min: Setup
- [ ] Clone repo: `git clone https://github.com/MStarRobotics/blt-mcp`
- [ ] Install: `pip install -e ".[dev]"`
- [ ] Copy `.env.example` to `.env`

### 10 min: Quick Start
- [ ] Run: `blt-mcp` (or `MCP_TRANSPORT=http blt-mcp` for HTTP)
- [ ] Observe startup logs (should see health check results)
- [ ] Test health endpoint: `curl http://localhost:8080/health` (if HTTP mode)

### 10 min: Resource Test
- [ ] Read README "Real-World Usage Examples"
- [ ] Try one example in code (e.g., call `get_issues()`)
- [ ] Verify structured response (JSON with issues)

### 10 min: Documentation Review
- [ ] Skim `ARCHITECTURE.md` (5 min) — Check design decisions are sound
- [ ] Skim `DEPLOYMENT.md` (5 min) — Verify cloud setup guidance exists

### 5 min: Code Quality Check
- [ ] Run tests: `pytest tests/ --tb=short` → all pass?
- [ ] Check coverage: Should be ≥70%

### 5 min: Sign-Off
- [ ] Mark evaluation checklist (8 sections, rate 1-5 each)
- [ ] Provide overall recommendation (⭐⭐⭐ / ⭐⭐ / ⭐ / ❌)
- [ ] Optional: Email submitter feedback

---

## Appendix B: Common Issues & Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'blt_mcp'"
**Solution**: Run `pip install -e ".[dev]"` from repo root to install in editable mode

### Issue: "BLT_API_KEY not found in environment"
**Solution**: Create `.env` file with `BLT_API_KEY=test_key` and `source .env` before running

### Issue: "Connection refused to bugheist.com/api/v1/"
**Solution**: Check internet connection; use mock server (`docker-compose -f docker-compose.mock.yml up`)

### Issue: "HTTP 429 Too Many Requests"
**Solution**: Normal rate limiting (60 req/min). Wait ~10 seconds and retry.

### Issue: "Tests fail with coverage <70%"
**Solution**: Check `pytest --cov` output for untested code. Add unit/integration tests as needed.

---

## Appendix C: Mentor Contact & Resources

**OWASP BLT**:
- GitHub: https://github.com/OWASP-BLT
- Main Repo: https://github.com/OWASP-BLT/BLT
- API Docs: https://bugheist.com/api/docs/

**MCP Protocol**:
- Official Spec: https://modelcontextprotocol.io
- Reference Implementations: https://github.com/modelcontextprotocol

**GSoC 2026**:
- GSoC Site: https://summerofcode.withgoogle.com
- OWASP Ideas: https://owasp.org/www-project-gsoc/

**Submitter Contact**:
- GitHub: [@MStarRobotics](https://github.com/MStarRobotics)
- Repository: https://github.com/MStarRobotics/blt-mcp
- Email: [Include submitter email here]

---

**Last Updated**: March 30, 2026  
**Version**: 1.0
