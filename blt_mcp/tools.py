"""
MCP Tools
=========
All BLT actions exposed as MCP Tools.
Tools have SIDE EFFECTS — they create, update, or delete data in BLT.

Operation Types (for AI safety):
  - read      — Safe, read-only, calls same result every time
  - idempotent— Modifies state but safe to retry (same result)
  - destructive— Modifies state, retriable but has side effects

Every tool has:
  - A JSON Schema for its input parameters
  - An operation type annotation (read/idempotent/destructive)
  - Input validation before the API call
  - Structured JSON response for AI agents to parse
"""

import logging
from typing import Any

from mcp.types import Tool

from .blt_client import BLTClient
from .config import Settings
from .idempotency import IdempotencyStore

logger = logging.getLogger("blt-mcp.tools")


_DESTRUCTIVE_TOOLS = {
    "submit_issue",
    "update_issue_status",
    "add_comment",
    "award_bacon",
}
_SETTINGS = Settings.from_env()
_IDEMPOTENCY_STORE = IdempotencyStore(
    db_path=_SETTINGS.idempotency_db_path,
    max_items=_SETTINGS.idempotency_cache_size,
)


def _tool(name: str, description: str, operation: str, **kwargs) -> Tool:
    """
    Helper to create a Tool with operation annotation.

    operation: "read" (safe), "idempotent" (modifies state, safe to retry), or "destructive"
    """
    tool = Tool(name=name, description=description, **kwargs)
    # Add operation as a custom field (MCP protocol allows additional fields)
    tool.operation = operation  # type: ignore
    return tool


# ── Tool definitions (JSON Schema) ───────────────────────────────────────────

TOOL_DEFINITIONS: list[Tool] = [

    _tool(
        name="submit_issue",
        description=(
            "Submit a new bug report to OWASP BLT. "
            "Provide the vulnerable URL, a clear description, and a label."
        ),
        operation="destructive",
        inputSchema={
            "type": "object",
            "required": ["url", "description", "label"],
            "properties": {
                "url": {
                    "type": "string",
                    "format": "uri",
                    "description": "The URL of the vulnerable page",
                },
                "description": {
                    "type": "string",
                    "minLength": 20,
                    "description": "Detailed description of the vulnerability",
                },
                "label": {
                    "type": "string",
                    "enum": ["general", "number", "functional", "performance",
                             "security", "typo", "design", "other"],
                    "description": "Category label for the issue",
                },
                "token": {
                    "type": "string",
                    "description": "Optional CSRF token",
                },
                "idempotency_key": {
                    "type": "string",
                    "description": "Optional key to prevent duplicate submissions on retries",
                },
            },
        },
    ),

    _tool(
        name="update_issue_status",
        description="Change the status of an existing BLT issue.",
        operation="destructive",
        inputSchema={
            "type": "object",
            "required": ["issue_id", "status"],
            "properties": {
                "issue_id": {
                    "type": "integer",
                    "description": "Numeric BLT issue ID",
                },
                "status": {
                    "type": "string",
                    "enum": ["open", "closed", "rejected", "duplicate"],
                    "description": "New status to apply",
                },
                "idempotency_key": {
                    "type": "string",
                    "description": "Optional key to avoid applying the same status change twice",
                },
            },
        },
    ),

    _tool(
        name="add_comment",
        description="Post a comment on a BLT issue.",
        operation="destructive",
        inputSchema={
            "type": "object",
            "required": ["issue_id", "body"],
            "properties": {
                "issue_id": {"type": "integer"},
                "body": {"type": "string", "minLength": 1},
                "idempotency_key": {
                    "type": "string",
                    "description": "Optional key to avoid duplicate comments",
                },
            },
        },
    ),

    _tool(
        name="award_bacon",
        description=(
            "Award BACON tokens to a contributor as a reward for quality security work. "
            "Requires admin-level API key."
        ),
        operation="destructive",
        inputSchema={
            "type": "object",
            "required": ["username", "amount", "reason"],
            "properties": {
                "username": {"type": "string"},
                "amount": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 10000,
                },
                "reason": {
                    "type": "string",
                    "minLength": 10,
                    "description": "Human-readable reason for the award",
                },
                "idempotency_key": {
                    "type": "string",
                    "description": "Optional key to avoid duplicate BACON awards",
                },
            },
        },
    ),

    _tool(
        name="get_issues",
        description="List BLT issues with optional filters.",
        operation="read",
        inputSchema={
            "type": "object",
            "properties": {
                "page": {"type": "integer", "default": 1},
                "page_size": {"type": "integer", "default": 20, "maximum": 100},
                "status": {
                    "type": "string",
                    "enum": ["open", "closed", "rejected"],
                },
                "label": {"type": "string"},
            },
        },
    ),

    _tool(
        name="get_issue",
        description="Fetch full detail for a single BLT issue by ID.",
        operation="read",
        inputSchema={
            "type": "object",
            "required": ["issue_id"],
            "properties": {
                "issue_id": {"type": "integer"},
            },
        },
    ),

    _tool(
        name="get_leaderboard",
        description="Fetch the BACON token leaderboard.",
        operation="read",
        inputSchema={
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "default": 20, "maximum": 100},
            },
        },
    ),

    _tool(
        name="get_contributor",
        description="Fetch profile and stats for a specific BLT contributor.",
        operation="read",
        inputSchema={
            "type": "object",
            "required": ["username"],
            "properties": {
                "username": {"type": "string"},
            },
        },
    ),

    _tool(
        name="search_issues",
        description="Search BLT issues by keyword in title or description.",
        operation="read",
        inputSchema={
            "type": "object",
            "required": ["query"],
            "properties": {
                "query": {"type": "string", "minLength": 2},
                "page": {"type": "integer", "default": 1},
            },
        },
    ),

    _tool(
        name="triage_issue",
        description=(
            "AI-assisted triage: fetch an issue and return a structured "
            "severity assessment with suggested next steps."
        ),
        operation="read",
        inputSchema={
            "type": "object",
            "required": ["issue_id"],
            "properties": {
                "issue_id": {"type": "integer"},
            },
        },
    ),

    _tool(
        name="get_platform_stats",
        description="Return aggregate BLT platform metrics.",
        operation="read",
        inputSchema={"type": "object", "properties": {}},
    ),
]


# ── Tool executor ─────────────────────────────────────────────────────────────

async def execute_tool(blt: BLTClient, name: str, args: dict[str, Any]) -> dict:
    """
    Dispatch a tool call by name and return a structured JSON result.

        Returns:
            - Success: {"tool": "...", "status": "success", "data": ...}
            - Error: {"tool": "...", "status": "error", "error": "...", ...}

    Raises: ValueError for unknown tool names
    """
    from .blt_client import BLTAPIError

    handlers = {
        "submit_issue":        _submit_issue,
        "update_issue_status": _update_issue_status,
        "add_comment":         _add_comment,
        "award_bacon":         _award_bacon,
        "get_issues":          _get_issues,
        "get_issue":           _get_issue,
        "get_leaderboard":     _get_leaderboard,
        "get_contributor":     _get_contributor,
        "search_issues":       _search_issues,
        "triage_issue":        _triage_issue,
        "get_platform_stats":  _get_platform_stats,
    }
    if name not in handlers:
        raise ValueError(f"Unknown tool: {name!r}")

    idempotency_key = args.get("idempotency_key") if isinstance(args, dict) else None
    cache_key = None
    if name in _DESTRUCTIVE_TOOLS and idempotency_key:
        cache_key = f"{name}:{idempotency_key}"
        cached = _IDEMPOTENCY_STORE.get(cache_key)
        if cached is not None:
            replay = dict(cached)
            replay["idempotent_replay"] = True
            logger.info("Tool %s replayed from idempotency cache", name)
            return replay

    try:
        logger.info("Executing tool: %s", name)
        result = await handlers[name](blt, dict(args))
        if cache_key and result.get("status") == "success":
            _IDEMPOTENCY_STORE.set(cache_key, dict(result))
        logger.info("Tool %s succeeded", name)
        return result
    except ValueError as e:
        logger.warning("Tool %s validation error: %s", name, e)
        return {
            "tool": name,
            "status": "error",
            "error": "validation_error",
            "message": str(e),
            "suggestion": (
                "Check the tool schema with list_tools() "
                f"to see required parameters for {name}"
            ),
        }
    except BLTAPIError as e:
        logger.warning("Tool %s API error (%s): %s", name, e.error_code, e.message)
        return {
            "tool": name,
            "status": "error",
            "error": e.error_code,
            "message": e.message,
            "context": e.context,
            "suggestion": e.suggestion,
        }
    except Exception as e:
        logger.error("Tool %s unexpected error: %s", name, e)
        return {
            "tool": name,
            "status": "error",
            "error": "unexpected",
            "message": f"Unexpected error: {e}",
            "suggestion": "Please try again or contact support",
        }


# ── Handlers ──────────────────────────────────────────────────────────────────

async def _submit_issue(blt: BLTClient, args: dict) -> dict:
    _require(args, "url", "description", "label")
    args.pop("idempotency_key", None)
    result = await blt.create_issue(args)
    return {
        "tool": "submit_issue",
        "status": "success",
        "issue": result,
        "blt_url": f"https://www.bugheist.com/issue/{result.get('id', '')}",
    }


async def _update_issue_status(blt: BLTClient, args: dict) -> dict:
    _require(args, "issue_id", "status")
    args.pop("idempotency_key", None)
    result = await blt.update_issue_status(args["issue_id"], args["status"])
    return {"tool": "update_issue_status", "status": "success", "issue": result}


async def _add_comment(blt: BLTClient, args: dict) -> dict:
    _require(args, "issue_id", "body")
    args.pop("idempotency_key", None)
    result = await blt.add_comment(args["issue_id"], args["body"])
    return {"tool": "add_comment", "status": "success", "comment": result}


async def _award_bacon(blt: BLTClient, args: dict) -> dict:
    _require(args, "username", "amount", "reason")
    args.pop("idempotency_key", None)
    result = await blt.award_bacon(args["username"], args["amount"], args["reason"])
    return {"tool": "award_bacon", "status": "success", "reward": result}


async def _get_issues(blt: BLTClient, args: dict) -> dict:
    data = await blt.get_issues(
        page=args.get("page", 1),
        page_size=args.get("page_size", 20),
        status=args.get("status"),
        label=args.get("label"),
    )
    return {"tool": "get_issues", "data": data}


async def _get_issue(blt: BLTClient, args: dict) -> dict:
    _require(args, "issue_id")
    data = await blt.get_issue(args["issue_id"])
    return {"tool": "get_issue", "data": data}


async def _get_leaderboard(blt: BLTClient, args: dict) -> dict:
    data = await blt.get_leaderboard(limit=args.get("limit", 20))
    return {"tool": "get_leaderboard", "data": data}


async def _get_contributor(blt: BLTClient, args: dict) -> dict:
    _require(args, "username")
    data = await blt.get_contributor(args["username"])
    return {"tool": "get_contributor", "data": data}


async def _search_issues(blt: BLTClient, args: dict) -> dict:
    _require(args, "query")
    # BLT supports ?search= param on the issues endpoint
    data = await blt._request(
        "GET", "issues/", params={"search": args["query"], "page": args.get("page", 1)}
    )
    return {"tool": "search_issues", "query": args["query"], "data": data}


async def _triage_issue(blt: BLTClient, args: dict) -> dict:
    """
    Fetch an issue and generate a structured triage report.
    In production this would call an LLM — for the prototype
    it returns a deterministic severity heuristic.
    """
    _require(args, "issue_id")
    issue = await blt.get_issue(args["issue_id"])

    label = issue.get("label", "general")
    severity_map = {
        "security":    "CRITICAL",
        "functional":  "HIGH",
        "performance": "MEDIUM",
        "general":     "LOW",
        "typo":        "INFO",
        "design":      "INFO",
        "other":       "LOW",
    }
    severity = severity_map.get(label, "LOW")

    return {
        "tool": "triage_issue",
        "issue_id": args["issue_id"],
        "severity": severity,
        "label": label,
        "suggested_status": "open",
        "suggested_actions": _triage_actions(severity),
        "raw_issue": issue,
    }


async def _get_platform_stats(blt: BLTClient, args: dict) -> dict:
    data = await blt.get_stats()
    return {"tool": "get_platform_stats", "data": data}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _require(args: dict, *keys: str):
    missing = [k for k in keys if k not in args]
    if missing:
        raise ValueError(f"Missing required arguments: {missing}")


def _triage_actions(severity: str) -> list[str]:
    actions = {
        "CRITICAL": [
            "Notify project owner immediately",
            "Request CVE assignment if applicable",
            "Award BACON tokens upon verified fix",
        ],
        "HIGH": [
            "Assign to a maintainer within 24h",
            "Request reproduction steps if missing",
        ],
        "MEDIUM": [
            "Add to the project backlog",
            "Label and tag appropriately",
        ],
        "LOW":  ["Acknowledge and monitor"],
        "INFO": ["Close if not actionable"],
    }
    return actions.get(severity, ["Review manually"])
