"""
BLT API Client
==============
Async HTTP client that wraps the OWASP BLT REST API.
Handles auth, rate limiting, retries, and response normalisation.

BLT live APIs:
  - Legacy: https://www.bugheist.com/api/v1/       (Django REST Framework)
  - Modern: https://api.owaspblt.org/               (Cloudflare Workers edge)

Official BLT repos:
  - Main: github.com/OWASP-BLT/BLT                  (Django monolith)
  - CLI: github.com/OWASP-BLT/BLT-CLI               (Command-line client)
  - Rewards: github.com/OWASP-BLT/BLT-Rewards       (BACON token system)
"""

import asyncio
import logging
import time
from datetime import datetime
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger("blt-mcp.client")

BLT_API_VERSION = "v1"

# ── Public API endpoints (documented for MCP resources) ──────────────────────

BLT_ENDPOINTS = {
    "issues": "GET /issues/ → paginated bug reports, filterable by status/label",
    "issue_detail": "GET /issues/{id}/ → single issue with full metadata",
    "leaderboard": "GET /leaderboard/ → BACON token rankings",
    "contributors": "GET /contributors/ → all contributors with stats",
    "contributor_detail": "GET /contributors/{username}/ → single profile",
    "projects": "GET /projects/ → registered organisations",
    "project_detail": "GET /projects/{id}/ → org detail with associated issues",
    "rewards": "GET /rewards/ → BACON transaction history",
    "stats": "GET /stats/ → platform-wide metrics",
    "hunts": "GET /hunts/ → bug bounty events (tournaments)",
    "domains": "GET /domains/ → target organisations and websites",
}

# ── Structured error types (sent to MCP clients) ───────────────────────────

class BLTAPIError(Exception):
    """Structured error response from BLT API with context for AI agents."""
    def __init__(
        self,
        error_code: str,
        message: str,
        http_status: int | None = None,
        context: dict | None = None,
        suggestion: str | None = None,
    ):
        self.error_code = error_code
        self.message = message
        self.http_status = http_status
        self.context = context or {}
        self.suggestion = suggestion
        super().__init__(message)

    def to_dict(self) -> dict:
        """Convert to structured response for AI agents."""
        return {
            "error": self.error_code,
            "message": self.message,
            "status": self.http_status,
            "context": self.context,
            "suggestion": self.suggestion,
        }


class RateLimitError(BLTAPIError):
    """Rate limit exceeded — client should back off."""
    def __init__(self, retry_after: int, context: dict | None = None):
        super().__init__(
            error_code="rate_limited",
            message="API rate limit exceeded",
            http_status=429,
            context=context or {},
            suggestion=f"Retry after {retry_after} seconds",
        )
        self.retry_after = retry_after


class AuthenticationError(BLTAPIError):
    """Authentication or authorization failed."""
    def __init__(self, reason: str = "unauthorized", context: dict | None = None):
        suggestions = {
            "expired": "Token has expired, refresh and retry",
            "invalid": "API key is invalid or malformed; verify BLT_API_KEY env var",
            "missing": "No API key provided; set BLT_API_KEY env var",
            "forbidden": "API key lacks permission for this operation",
        }
        super().__init__(
            error_code=f"auth_{reason}",
            message=f"Authentication failed: {reason}",
            http_status=401 if reason != "forbidden" else 403,
            context=context or {},
            suggestion=suggestions.get(reason, "Check authentication configuration"),
        )


class NotFoundError(BLTAPIError):
    """Resource not found on BLT API."""
    def __init__(self, resource_type: str, resource_id: str | int, context: dict | None = None):
        super().__init__(
            error_code="not_found",
            message=f"{resource_type} not found: {resource_id}",
            http_status=404,
            context=context or {},
            suggestion=f"Check that the {resource_type} ID is valid; browse blt://{resource_type.lower()}s for available IDs",
        )


class RateLimiter:
    """Token-bucket rate limiter: max 60 requests/minute to BLT API."""

    def __init__(self, calls: int = 60, period: float = 60.0):
        self._calls = calls
        self._period = period
        self._tokens = calls
        self._last_refill = asyncio.get_event_loop().time()
        self._lock = asyncio.Lock()

    async def acquire(self):
        async with self._lock:
            now = asyncio.get_event_loop().time()
            elapsed = now - self._last_refill
            refill = (elapsed / self._period) * self._calls
            self._tokens = min(self._calls, self._tokens + refill)
            self._last_refill = now
            if self._tokens < 1:
                sleep_for = self._period / self._calls
                logger.warning("Rate limit hit, sleeping %.2fs", sleep_for)
                await asyncio.sleep(sleep_for)
                self._tokens = 0
            else:
                self._tokens -= 1


class BLTClient:
    """
    Async client for the OWASP BLT REST API.

    Usage::

        async with BLTClient(...) as blt:
            issues = await blt.get_issues()
    """

    def __init__(self, base_url: str, api_key: str = "", timeout: float = 15.0):
        self.base_url = base_url.rstrip("/")
        self.api_url = f"{self.base_url}/api/{BLT_API_VERSION}"
        self._api_key = api_key
        self._timeout = timeout
        self._limiter = RateLimiter()
        self._client: httpx.AsyncClient | None = None

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "User-Agent": "blt-mcp/0.1 (github.com/MStarRobotics/blt-mcp)",
        }
        if self._api_key:
            headers["Authorization"] = f"Token {self._api_key}"
        return headers

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                headers=self._headers(),
                timeout=self._timeout,
                follow_redirects=True,
            )
        return self._client

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()

    async def health_check(self) -> dict:
        """
        Verify BLT API is reachable and responding.
        Returns: {"status": "ok", "endpoint": "...", "latency_ms": ...}
        Raises: BLTAPIError if API is unreachable
        """
        start = time.time()
        logger.info("Health check: testing BLT API at %s", self.api_url)
        try:
            client = await self._get_client()
            resp = await client.get(
                f"{self.api_url}/stats/",  # lightweight endpoint
                timeout=5.0,
            )
            latency_ms = (time.time() - start) * 1000
            
            if resp.status_code == 200:
                logger.info("Health check OK (%.1fms)", latency_ms)
                return {
                    "status": "ok",
                    "endpoint": self.api_url,
                    "latency_ms": latency_ms,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            elif resp.status_code == 401:
                raise AuthenticationError("missing", {"endpoint": self.api_url})
            elif resp.status_code == 404:
                raise BLTAPIError(
                    "endpoint_not_found",
                    f"BLT API endpoint not found: {self.api_url}",
                    http_status=404,
                    suggestion="Verify BLT_BASE_URL is correct; legacy URLs use /api/v1/, modern uses /api/v2/",
                )
            else:
                raise BLTAPIError(
                    "health_check_failed",
                    f"BLT API health check returned {resp.status_code}",
                    http_status=resp.status_code,
                )
        except (httpx.ConnectError, httpx.ReadTimeout, asyncio.TimeoutError) as e:
            logger.error("Health check failed: %s", e)
            raise BLTAPIError(
                "unreachable",
                f"Cannot reach BLT API: {e}",
                context={"endpoint": self.api_url, "error": str(e)},
                suggestion="Check network connectivity and BLT_BASE_URL configuration",
            )

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    async def _request(self, method: str, path: str, **kwargs) -> Any:
        """
        Make an HTTP request to BLT API with error handling.
        Raises: BLTAPIError with structured context instead of raw httpx exceptions.
        """
        await self._limiter.acquire()
        client = await self._get_client()
        url = f"{self.api_url}/{path.lstrip('/')}"
        
        # Log request with debug level
        logger.debug("API request: %s %s", method.upper(), url)
        if logger.isEnabledFor(logging.DEBUG):
            if "json" in kwargs:
                logger.debug("  → payload: %s", kwargs["json"])
        
        try:
            resp = await client.request(method, url, **kwargs)
            
            # Handle rate limiting
            if resp.status_code == 429:
                retry_after = int(resp.headers.get("Retry-After", 60))
                logger.warning("Rate limit hit (429); retry after %ds", retry_after)
                raise RateLimitError(
                    retry_after=retry_after,
                    context={"url": url, "method": method},
                )
            
            # Handle authentication errors
            if resp.status_code == 401:
                logger.warning("Authentication failed (401) for %s %s", method, url)
                raise AuthenticationError(
                    "expired" if self._api_key else "missing",
                    context={"url": url},
                )
            
            if resp.status_code == 403:
                logger.warning("Permission denied (403) for %s %s", method, url)
                raise AuthenticationError(
                    "forbidden",
                    context={"url": url, "method": method},
                )
            
            # Handle not found
            if resp.status_code == 404:
                logger.warning("Resource not found (404): %s", url)
                # Try to extract resource type and ID from URL
                path_parts = url.split("/")
                resource_type = path_parts[-2] if len(path_parts) >= 2 else "resource"
                resource_id = path_parts[-1] if len(path_parts) >= 1 else "unknown"
                raise NotFoundError(resource_type, resource_id, context={"url": url})
            
            # Handle other HTTP errors
            if resp.status_code >= 400:
                logger.error("API error %d for %s %s", resp.status_code, method, url)
                try:
                    error_data = resp.json()
                    detail = error_data.get("detail", error_data.get("message", str(error_data)))
                except Exception:
                    detail = resp.text
                raise BLTAPIError(
                    error_code=f"http_{resp.status_code}",
                    message=f"API returned {resp.status_code}",
                    http_status=resp.status_code,
                    context={"url": url, "detail": detail},
                )
            
            # Success — parse and return
            data = resp.json()
            logger.debug("API response: %d (%.0f items)", resp.status_code, len(data) if isinstance(data, list) else 1)
            return data
            
        except BLTAPIError:
            # Re-raise our structured errors
            raise
        except httpx.RequestError as e:
            logger.error("Request failed: %s", e)
            raise BLTAPIError(
                error_code="request_failed",
                message=f"Failed to reach BLT API: {e}",
                context={"url": url, "error": str(e)},
                suggestion="Check network connectivity and BLT_BASE_URL",
            )

    async def get_issues(
        self,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        label: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> dict:
        """
        Fetch issues with pagination and filtering.
        
        Args:
            page: Page number (for pagination) [1]
            page_size: Items per page [20]
            status: Filter by status (open, closed, reviewing, etc.)
            label: Filter by label (security, typo, design, etc.)
            limit: Limit results (alternative to page_size)
            offset: Skip N results (alternative to page)
        
        Raises: NotFoundError if no issues match, other BLTAPIError on API errors
        """
        params = {"page": page}
        if page_size:
            params["page_size"] = page_size
        if status:
            params["status"] = status
        if label:
            params["label"] = label
        if limit:
            params["limit"] = limit
        if offset:
            params["offset"] = offset
        
        logger.info("Fetching issues: page=%d, page_size=%d, status=%s, label=%s", 
                   page, page_size, status, label)
        return await self._request("GET", "issues/", params=params)

    async def get_issue(self, issue_id: int) -> dict:
        """
        Fetch a single issue by ID.
        
        Args: issue_id: Numeric BLT issue ID
        Raises: NotFoundError if issue doesn't exist
        """
        logger.info("Fetching issue #%d", issue_id)
        return await self._request("GET", f"issues/{issue_id}/")

    async def create_issue(self, payload: dict) -> dict:
        """Create a new bug report on BLT."""
        logger.info("Creating new issue: url=%s, label=%s", payload.get("url"), payload.get("label"))
        return await self._request("POST", "issues/", json=payload)

    async def update_issue_status(self, issue_id: int, status: str) -> dict:
        """Update the status of an existing issue (destructive operation)."""
        logger.info("Updating issue #%d status to: %s", issue_id, status)
        return await self._request(
            "PATCH", f"issues/{issue_id}/", json={"status": status}
        )

    async def add_comment(self, issue_id: int, body: str) -> dict:
        """Add a comment to an issue (destructive operation)."""
        logger.info("Adding comment to issue #%d", issue_id)
        return await self._request(
            "POST", f"issues/{issue_id}/comments/", json={"body": body}
        )

    # ── Leaderboard ───────────────────────────────────────────────────────────

    async def get_leaderboard(self, limit: int = 50, month: int | None = None, year: int | None = None) -> dict:
        """
        Fetch BACON token leaderboard.
        
        Args:
            limit: Max contributors to return [50]
            month: Filter by month (1-12), optional
            year: Filter by year (e.g., 2026), optional
        """
        params = {"limit": limit}
        if month:
            params["month"] = month
        if year:
            params["year"] = year
        logger.info("Fetching leaderboard: limit=%d%s", limit, 
                   f", month={month}, year={year}" if (month or year) else "")
        return await self._request("GET", "leaderboard/", params=params)

    # ── Contributors ──────────────────────────────────────────────────────────

    async def get_contributors(self, page: int = 1, limit: int | None = None) -> dict:
        """Fetch all contributors (paginated)."""
        params = {"page": page}
        if limit:
            params["limit"] = limit
        logger.info("Fetching contributors: page=%d", page)
        return await self._request("GET", "contributors/", params=params)

    async def get_contributor(self, username: str) -> dict:
        """Fetch a single contributor profile by username."""
        logger.info("Fetching contributor: %s", username)
        return await self._request("GET", f"contributors/{username}/")

    # ── Projects / Organisations ──────────────────────────────────────────────

    async def get_projects(self, limit: int | None = None) -> dict:
        """Fetch all registered organisations / projects."""
        params = {}
        if limit:
            params["limit"] = limit
        logger.info("Fetching projects")
        return await self._request("GET", "projects/", params=params)

    async def get_project(self, project_id: int) -> dict:
        """Fetch details for a specific project/organisation."""
        logger.info("Fetching project #%d", project_id)
        return await self._request("GET", f"projects/{project_id}/")

    # ── BACON Rewards ─────────────────────────────────────────────────────────

    async def get_rewards(self, username: str | None = None) -> dict:
        """Fetch BACON reward history, optionally filtered by username."""
        params = {}
        if username:
            params["user"] = username
            logger.info("Fetching rewards for: %s", username)
        else:
            logger.info("Fetching all rewards")
        return await self._request("GET", "rewards/", params=params)

    async def award_bacon(self, username: str, amount: int, reason: str) -> dict:
        """Award BACON tokens to a contributor (requires admin API key — destructive)."""
        logger.warning("Awarding %d BACON to %s for: %s", amount, username, reason)
        return await self._request(
            "POST",
            "rewards/award/",
            json={"user": username, "amount": amount, "reason": reason},
        )

    # ── Platform stats ────────────────────────────────────────────────────────

    async def get_stats(self) -> dict:
        """Fetch aggregate platform statistics."""
        logger.info("Fetching platform stats")
        return await self._request("GET", "stats/")

    # ── Hunts (Bug Bounty Events) ─────────────────────────────────────────────

    async def get_hunts(self, page: int = 1, status: str | None = None) -> dict:
        """
        Fetch bug bounty hunt events.
        
        Args:
            page: Pagination page [1]
            status: Filter by status (active, upcoming, previous)
        """
        params = {"page": page}
        if status:
            params["status"] = status
        logger.info("Fetching hunts: page=%d, status=%s", page, status)
        return await self._request("GET", "hunts/", params=params)

    async def get_hunt(self, hunt_id: int) -> dict:
        """Fetch details for a specific hunt."""
        logger.info("Fetching hunt #%d", hunt_id)
        return await self._request("GET", f"hunts/{hunt_id}/")
