"""
MCP Resources
=============
Maps every blt:// URI to a BLT API call.
Resources are READ-ONLY — they expose BLT data without side effects.

Structured error responses:
  - If a resource fails to fetch, returns {"error": "...", "message": "...", "suggestion": "..."}
  - Errors include: not_found (404), auth_expired (401), rate_limited (429), unreachable (timeout)
"""

import logging
import re
from typing import Any
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

from .blt_client import BLTClient, BLTAPIError

logger = logging.getLogger("blt-mcp.resources")

# URI pattern → handler mapping
_ROUTE_PATTERNS = [
    (re.compile(r"^blt://issues(?:\?.*)?$"),                   "_issues_list"),
    (re.compile(r"^blt://issues/(\d+)(?:\?.*)?$"),             "_issue_detail"),
    (re.compile(r"^blt://leaderboard(?:\?.*)?$"),              "_leaderboard"),
    (re.compile(r"^blt://contributors(?:\?.*)?$"),             "_contributors"),
    (re.compile(r"^blt://contributors/([^?/]+)(?:\?.*)?$"),    "_contributor_detail"),
    (re.compile(r"^blt://projects(?:\?.*)?$"),                 "_projects"),
    (re.compile(r"^blt://projects/(\d+)(?:\?.*)?$"),           "_project_detail"),
    (re.compile(r"^blt://rewards(?:\?.*)?$"),                  "_rewards"),
    (re.compile(r"^blt://stats(?:\?.*)?$"),                    "_stats"),
    (re.compile(r"^blt://hunts(?:\?.*)?$"),                    "_hunts"),
    (re.compile(r"^blt://hunts/(\d+)(?:\?.*)?$"),              "_hunt_detail"),
    (re.compile(r"^blt://ecosystem(?:\?.*)?$"),                "_ecosystem"),
    (re.compile(r"^blt://api-endpoints(?:\?.*)?$"),            "_api_endpoints"),
]

def _parse_uri_params(uri: str) -> dict:
    """Parse query parameters from blt:// URI. Example: blt://issues?limit=10&offset=20"""
    parsed = urlparse(uri)
    params = {}
    if parsed.query:
        for key, values in parse_qs(parsed.query).items():
            params[key] = values[0] if values else None
    return params

def _now() -> str:
    """Current timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()

def _error_response(error: BLTAPIError, uri: str) -> dict:
    """Convert BLTAPIError to structured response for AI agents."""
    return {
        "resource": uri,
        "error": error.error_code,
        "message": error.message,
        "status": error.http_status,
        "context": error.context,
        "suggestion": error.suggestion,
        "fetched_at": _now(),
    }


async def get_resource(blt: BLTClient, uri: str) -> Any:
    """
    Route a blt:// URI to the correct BLT API call.
    
    Returns structured response:
      - Success: {"resource": "blt://...", "fetched_at": "...", "data": {...}}
      - Error: {"error": "...", "message": "...", "suggestion": "..."}
    """
    uri = uri.strip()

    for pattern, handler_name in _ROUTE_PATTERNS:
        m = pattern.match(uri)
        if m:
            handler = _HANDLERS[handler_name]
            try:
                return await handler(blt, uri, *m.groups())
            except BLTAPIError as e:
                logger.warning("Resource error (%s): %s", e.error_code, e.message)
                return _error_response(e, uri)
            except Exception as e:
                logger.error("Unexpected error fetching %s: %s", uri, e)
                return {
                    "resource": uri,
                    "error": "unexpected",
                    "message": str(e),
                    "suggestion": "Please try again or contact support if the issue persists",
                }

    # Unknown URI
    return {
        "error": "unknown_uri",
        "message": f"Unknown blt:// URI: {uri!r}",
        "suggestion": "Try one of: blt://issues, blt://leaderboard, blt://contributors, blt://projects, blt://rewards, blt://stats, blt://hunts",
    }


# ── Individual handlers ───────────────────────────────────────────────────────

async def _issues_list(blt: BLTClient, uri: str) -> dict:
    """Fetch all issues (paginated)."""
    params = _parse_uri_params(uri)
    page_size = int(params.get("limit", 50))
    page = int(params.get("page", 1))
    status = params.get("status")
    label = params.get("label")
    
    logger.info("Fetching issues: page=%d, page_size=%d", page, page_size)
    data = await blt.get_issues(page=page, page_size=page_size, status=status, label=label)
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": data,
    }


async def _issue_detail(blt: BLTClient, uri: str, issue_id: str) -> dict:
    """Fetch a single issue by ID."""
    logger.info("Fetching issue #%s", issue_id)
    data = await blt.get_issue(int(issue_id))
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": data,
    }


async def _leaderboard(blt: BLTClient, uri: str) -> dict:
    """Fetch BACON leaderboard."""
    params = _parse_uri_params(uri)
    limit = int(params.get("limit", 50))
    month = int(params["month"]) if params.get("month") else None
    year = int(params["year"]) if params.get("year") else None
    
    logger.info("Fetching leaderboard: limit=%d", limit)
    data = await blt.get_leaderboard(limit=limit, month=month, year=year)
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": data,
    }


async def _contributors(blt: BLTClient, uri: str) -> dict:
    """Fetch all contributors (paginated)."""
    params = _parse_uri_params(uri)
    page = int(params.get("page", 1))
    
    logger.info("Fetching contributors: page=%d", page)
    data = await blt.get_contributors(page=page)
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": data,
    }


async def _contributor_detail(blt: BLTClient, uri: str, username: str) -> dict:
    """Fetch a single contributor profile."""
    logger.info("Fetching contributor: %s", username)
    data = await blt.get_contributor(username)
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": data,
    }


async def _projects(blt: BLTClient, uri: str) -> dict:
    """Fetch all projects/organisations."""
    logger.info("Fetching projects")
    data = await blt.get_projects()
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": data,
    }


async def _project_detail(blt: BLTClient, uri: str, project_id: str) -> dict:
    """Fetch a single project/organisation."""
    logger.info("Fetching project #%s", project_id)
    data = await blt.get_project(int(project_id))
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": data,
    }


async def _rewards(blt: BLTClient, uri: str) -> dict:
    """Fetch BACON reward history."""
    params = _parse_uri_params(uri)
    username = params.get("user")
    
    logger.info("Fetching rewards%s", f" for {username}" if username else "")
    data = await blt.get_rewards(username=username)
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": data,
    }


async def _stats(blt: BLTClient, uri: str) -> dict:
    """Fetch platform statistics."""
    logger.info("Fetching platform stats")
    data = await blt.get_stats()
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": data,
    }


async def _hunts(blt: BLTClient, uri: str) -> dict:
    """Fetch bug bounty hunts."""
    params = _parse_uri_params(uri)
    page = int(params.get("page", 1))
    status = params.get("status")
    
    logger.info("Fetching hunts: page=%d, status=%s", page, status)
    data = await blt.get_hunts(page=page, status=status)
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": data,
    }


async def _hunt_detail(blt: BLTClient, uri: str, hunt_id: str) -> dict:
    """Fetch a single hunt event."""
    logger.info("Fetching hunt #%s", hunt_id)
    data = await blt.get_hunt(int(hunt_id))
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": data,
    }


async def _ecosystem(blt: BLTClient, uri: str) -> dict:
    """
    Ecosystem integration information.
    References related BLT projects that MCP can integrate with.
    """
    logger.info("Fetching ecosystem integration info")
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": {
            "ecosystem": "OWASP Bug Bounty Level Tracking (BLT)",
            "main_repo": "https://github.com/OWASP-BLT/BLT",
            "api_base": "https://www.bugheist.com/api/v1/",
            "projects": [
                {
                    "name": "BLT-Rewards",
                    "repo": "https://github.com/OWASP-BLT/BLT-Rewards",
                    "description": "BACON token system and rewards management",
                    "mcp_integration": "award_bacon tool, blt://rewards resource",
                },
                {
                    "name": "BLT-CLI",
                    "repo": "https://github.com/OWASP-BLT/BLT-CLI",
                    "description": "Command-line interface for BLT",
                    "mcp_integration": "MCP server can serve as backend for CLI",
                },
                {
                    "name": "BLT-Flutter",
                    "repo": "https://github.com/OWASP-BLT/BLT-Flutter",
                    "description": "Official mobile app",
                    "mcp_integration": "Same API endpoints used by mobile app",
                },
                {
                    "name": "BLT-Monitor",
                    "repo": "https://github.com/OWASP-BLT/BLT-Monitor",
                    "description": "Automated website monitoring for targets",
                    "mcp_integration": "Potential monitor_domain tool",
                },
                {
                    "name": "BLT-OWASP-Projects",
                    "repo": "https://github.com/OWASP-BLT/BLT-OWASP-Projects",
                    "description": "OWASP project integration and tracking",
                    "mcp_integration": "Planned blt://owasp-projects resource",
                },
                {
                    "name": "BLT-Next",
                    "repo": "https://github.com/OWASP-BLT/BLT-Next",
                    "description": "Modern React frontend",
                    "mcp_integration": "Consumes same API as MCP server",
                },
            ],
            "documentation": "https://github.com/OWASP-BLT/BLT#readme",
            "gsoc_project": "https://github.com/OWASP-BLT/BLT#gsoc-ideas",
        }
    }


async def _api_endpoints(blt: BLTClient, uri: str) -> dict:
    """
    Reference documentation for all public API endpoints.
    Useful for understanding what's available.
    """
    logger.info("Fetching API endpoint documentation")
    from .blt_client import BLT_ENDPOINTS
    
    return {
        "resource": uri,
        "fetched_at": _now(),
        "data": {
            "api_version": "v1",
            "base_url": "https://www.bugheist.com/api/v1/",
            "auth": "Bearer Token (Django REST Framework Token Auth)",
            "rate_limit": "60 requests/minute",
            "endpoints": BLT_ENDPOINTS,
            "docs": "https://github.com/OWASP-BLT/BLT#api-reference",
        }
    }


# Handler registry
_HANDLERS = {
    "_issues_list":       _issues_list,
    "_issue_detail":      _issue_detail,
    "_leaderboard":       _leaderboard,
    "_contributors":      _contributors,
    "_contributor_detail": _contributor_detail,
    "_projects":          _projects,
    "_project_detail":    _project_detail,
    "_rewards":           _rewards,
    "_stats":             _stats,
    "_hunts":             _hunts,
    "_hunt_detail":       _hunt_detail,
    "_ecosystem":         _ecosystem,
    "_api_endpoints":     _api_endpoints,
}
