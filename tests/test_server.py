"""
Test Suite — BLT-MCP
====================
Covers: auth, resource routing, tool dispatch, prompt rendering, rate limiting.
Run: pytest tests/ -v --cov=blt_mcp --cov-report=term-missing
"""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from blt_mcp.auth import APIKeyAuth
from blt_mcp.blt_client import BLTClient
from blt_mcp.http_auth import extract_auth_key, is_authorized
from blt_mcp.prompts import render_prompt
from blt_mcp.resources import get_resource
from blt_mcp.tools import execute_tool, TOOL_DEFINITIONS


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def auth():
    return APIKeyAuth(valid_keys=["test-key-abc", "test-key-xyz"])


@pytest.fixture
def mock_blt():
    """BLT client with all API calls mocked."""
    blt = MagicMock(spec=BLTClient)
    blt.get_issues = AsyncMock(return_value={
        "count": 2,
        "results": [
            {"id": 1, "url": "https://example.com/xss", "label": "security",
             "description": "XSS in search box", "status": "open"},
            {"id": 2, "url": "https://example.com/sqli", "label": "security",
             "description": "SQLi in login form", "status": "open"},
        ]
    })
    blt.get_issue = AsyncMock(return_value={
        "id": 1, "url": "https://example.com/xss", "label": "security",
        "description": "Reflected XSS in search parameter", "status": "open",
        "comments": [], "votes": 3,
    })
    blt.create_issue = AsyncMock(return_value={
        "id": 42, "url": "https://example.com/new", "status": "open"
    })
    blt.update_issue_status = AsyncMock(return_value={"id": 1, "status": "closed"})
    blt.add_comment = AsyncMock(return_value={"id": 99, "body": "thanks"})
    blt.award_bacon = AsyncMock(return_value={"user": "alice", "amount": 100, "tx": "abc123"})
    blt.get_leaderboard = AsyncMock(return_value={
        "results": [{"username": "alice", "bacon": 500}, {"username": "bob", "bacon": 300}]
    })
    blt.get_contributors = AsyncMock(return_value={"results": [{"username": "alice"}]})
    blt.get_contributor = AsyncMock(return_value={"username": "alice", "bacon": 500, "issues": 42})
    blt.get_projects = AsyncMock(return_value={"results": [{"id": 1, "name": "TestCorp"}]})
    blt.get_project = AsyncMock(return_value={"id": 1, "name": "TestCorp"})
    blt.get_rewards = AsyncMock(return_value={"results": []})
    blt.get_stats = AsyncMock(return_value={"total_issues": 9999, "total_users": 4200})
    blt._request = AsyncMock(return_value={"count": 0, "results": []})
    return blt


# ── Auth tests ────────────────────────────────────────────────────────────────

class TestAPIKeyAuth:

    def test_valid_key_accepted(self, auth):
        assert auth.validate("test-key-abc") is True

    def test_valid_second_key(self, auth):
        assert auth.validate("test-key-xyz") is True

    def test_invalid_key_rejected(self, auth):
        assert auth.validate("wrong-key") is False

    def test_empty_key_rejected(self, auth):
        assert auth.validate("") is False

    def test_partial_key_rejected(self, auth):
        assert auth.validate("test-key") is False

    def test_keys_stored_as_hashes(self, auth):
        # Raw keys must not appear in the stored set
        assert "test-key-abc" not in auth._hashed
        assert "test-key-xyz" not in auth._hashed


class TestHTTPAuthHelpers:

    def test_extract_auth_key_from_bearer_header(self):
        headers = {"authorization": "Bearer test-key-abc"}
        assert extract_auth_key(headers) == "test-key-abc"

    def test_extract_auth_key_from_x_api_key_header(self):
        headers = {"x-api-key": "test-key-xyz"}
        assert extract_auth_key(headers) == "test-key-xyz"

    def test_is_authorized_returns_bool(self):
        headers = {"authorization": "Bearer test-key-abc"}
        auth = APIKeyAuth(["test-key-abc"])
        assert isinstance(is_authorized(headers, True, auth), bool)


# ── Resource tests ────────────────────────────────────────────────────────────

class TestResources:

    @pytest.mark.asyncio
    async def test_issues_list(self, mock_blt):
        result = await get_resource(mock_blt, "blt://issues")
        assert result["resource"] == "blt://issues"
        assert "data" in result
        mock_blt.get_issues.assert_called_once()

    @pytest.mark.asyncio
    async def test_issue_detail(self, mock_blt):
        result = await get_resource(mock_blt, "blt://issues/1")
        assert result["resource"] == "blt://issues/1"
        mock_blt.get_issue.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_leaderboard(self, mock_blt):
        result = await get_resource(mock_blt, "blt://leaderboard")
        assert result["resource"] == "blt://leaderboard"
        mock_blt.get_leaderboard.assert_called_once()

    @pytest.mark.asyncio
    async def test_contributors(self, mock_blt):
        result = await get_resource(mock_blt, "blt://contributors")
        assert result["resource"] == "blt://contributors"

    @pytest.mark.asyncio
    async def test_contributor_detail(self, mock_blt):
        result = await get_resource(mock_blt, "blt://contributors/alice")
        assert result["resource"] == "blt://contributors/alice"
        mock_blt.get_contributor.assert_called_once_with("alice")

    @pytest.mark.asyncio
    async def test_stats(self, mock_blt):
        result = await get_resource(mock_blt, "blt://stats")
        assert result["resource"] == "blt://stats"

    @pytest.mark.asyncio
    async def test_unknown_uri_raises(self, mock_blt):
        result = await get_resource(mock_blt, "blt://nonexistent")
        assert result["error"] == "unknown_uri"
        assert "Unknown blt:// URI" in result["message"]

    @pytest.mark.asyncio
    async def test_result_contains_fetched_at(self, mock_blt):
        result = await get_resource(mock_blt, "blt://stats")
        assert "fetched_at" in result


# ── Tool tests ────────────────────────────────────────────────────────────────

class TestTools:

    def test_all_tool_definitions_have_required_fields(self):
        for tool in TOOL_DEFINITIONS:
            assert tool.name, "Tool missing name"
            assert tool.description, f"Tool {tool.name} missing description"
            assert tool.inputSchema, f"Tool {tool.name} missing inputSchema"

    @pytest.mark.asyncio
    async def test_submit_issue(self, mock_blt):
        result = await execute_tool(mock_blt, "submit_issue", {
            "url": "https://example.com/xss",
            "description": "Reflected XSS in the search parameter allows JS injection",
            "label": "security",
        })
        assert result["tool"] == "submit_issue"
        assert result["status"] == "success"
        assert "blt_url" in result

    @pytest.mark.asyncio
    async def test_submit_issue_idempotency_replay(self, mock_blt):
        unique_key = f"submit-{uuid4()}"
        args = {
            "url": "https://example.com/xss",
            "description": "Reflected XSS in the search parameter allows JS injection",
            "label": "security",
            "idempotency_key": unique_key,
        }
        first = await execute_tool(mock_blt, "submit_issue", args)
        second = await execute_tool(mock_blt, "submit_issue", args)

        assert first["status"] == "success"
        assert second["status"] == "success"
        assert second["idempotent_replay"] is True
        assert mock_blt.create_issue.await_count == 1

    @pytest.mark.asyncio
    async def test_submit_issue_missing_required_fields(self, mock_blt):
        result = await execute_tool(mock_blt, "submit_issue", {"url": "https://x.com"})
        assert result["status"] == "error"
        assert result["error"] == "validation_error"
        assert "Missing required" in result["message"]

    @pytest.mark.asyncio
    async def test_update_issue_status(self, mock_blt):
        result = await execute_tool(mock_blt, "update_issue_status", {
            "issue_id": 1, "status": "closed"
        })
        assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_add_comment(self, mock_blt):
        result = await execute_tool(mock_blt, "add_comment", {
            "issue_id": 1, "body": "Confirmed and fixed in v2.3.1"
        })
        assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_award_bacon(self, mock_blt):
        result = await execute_tool(mock_blt, "award_bacon", {
            "username": "alice", "amount": 100, "reason": "Found critical XSS in auth flow"
        })
        assert result["status"] == "success"
        assert result["reward"]["user"] == "alice"

    @pytest.mark.asyncio
    async def test_get_issues(self, mock_blt):
        result = await execute_tool(mock_blt, "get_issues", {"status": "open"})
        assert result["tool"] == "get_issues"
        assert "data" in result

    @pytest.mark.asyncio
    async def test_triage_issue_severity_mapping(self, mock_blt):
        # security label → CRITICAL
        mock_blt.get_issue = AsyncMock(return_value={
            "id": 1, "label": "security", "url": "https://x.com", "description": "XSS"
        })
        result = await execute_tool(mock_blt, "triage_issue", {"issue_id": 1})
        assert result["severity"] == "CRITICAL"
        assert len(result["suggested_actions"]) > 0

    @pytest.mark.asyncio
    async def test_triage_issue_typo_is_info(self, mock_blt):
        mock_blt.get_issue = AsyncMock(return_value={
            "id": 2, "label": "typo", "url": "https://x.com", "description": "typo"
        })
        result = await execute_tool(mock_blt, "triage_issue", {"issue_id": 2})
        assert result["severity"] == "INFO"

    @pytest.mark.asyncio
    async def test_unknown_tool_raises(self, mock_blt):
        with pytest.raises(ValueError, match="Unknown tool"):
            await execute_tool(mock_blt, "nonexistent_tool", {})

    @pytest.mark.asyncio
    async def test_get_platform_stats(self, mock_blt):
        result = await execute_tool(mock_blt, "get_platform_stats", {})
        assert result["tool"] == "get_platform_stats"


# ── Prompt tests ──────────────────────────────────────────────────────────────

class TestPrompts:

    def test_triage_prompt_renders(self):
        result = render_prompt("triage_vulnerability", {
            "issue_id": "42",
            "issue_description": "SQL injection in login endpoint",
            "affected_url": "https://example.com/login",
        })
        assert result.description == "Triage report for BLT issue #42"
        assert len(result.messages) == 1
        assert "42" in result.messages[0].content.text
        assert "SQL injection" in result.messages[0].content.text

    def test_remediation_prompt_renders(self):
        result = render_prompt("plan_remediation", {
            "issue_id": "7",
            "severity": "HIGH",
            "label": "security",
            "description": "CSRF missing on state-changing forms",
        })
        assert "HIGH" in result.messages[0].content.text
        assert "CSRF" in result.messages[0].content.text

    def test_contribution_review_renders(self):
        result = render_prompt("review_contribution", {
            "username": "alice",
            "issues_submitted": "15",
            "issues_resolved": "12",
        })
        assert "alice" in result.messages[0].content.text
        assert "15" in result.messages[0].content.text

    def test_security_report_renders(self):
        result = render_prompt("generate_security_report", {
            "project_name": "Acme Corp",
            "open_issue_count": "24",
            "critical_count": "3",
        })
        assert "Acme Corp" in result.messages[0].content.text

    def test_onboard_contributor_renders(self):
        result = render_prompt("onboard_contributor", {
            "username": "new_hacker",
            "interests": "XSS, CSRF",
        })
        assert "new_hacker" in result.messages[0].content.text

    def test_unknown_prompt_raises(self):
        with pytest.raises(ValueError, match="Unknown prompt"):
            render_prompt("nonexistent_prompt", {})


# ── Integration smoke test ────────────────────────────────────────────────────

class TestIntegrationSmoke:
    """
    End-to-end flow: submit issue → triage → add comment → award BACON.
    Uses fully mocked BLT client.
    """

    @pytest.mark.asyncio
    async def test_full_workflow(self, mock_blt):
        # 1. Submit
        submitted = await execute_tool(mock_blt, "submit_issue", {
            "url": "https://target.com/search?q=<script>",
            "description": (
                "Reflected XSS in search results — "
                "script tag executes in victim browser"
            ),
            "label": "security",
        })
        assert submitted["status"] == "success"
        issue_id = submitted["issue"]["id"]  # 42

        # 2. Triage
        mock_blt.get_issue = AsyncMock(return_value={
            "id": issue_id, "label": "security",
            "url": "https://target.com/search",
            "description": "Reflected XSS"
        })
        triaged = await execute_tool(mock_blt, "triage_issue", {"issue_id": issue_id})
        assert triaged["severity"] == "CRITICAL"

        # 3. Comment
        commented = await execute_tool(mock_blt, "add_comment", {
            "issue_id": issue_id,
            "body": f"Triaged as {triaged['severity']}. Fix required before next release.",
        })
        assert commented["status"] == "success"

        # 4. Award BACON
        awarded = await execute_tool(mock_blt, "award_bacon", {
            "username": "alice",
            "amount": 200,
            "reason": f"Found CRITICAL XSS in search (issue #{issue_id})",
        })
        assert awarded["status"] == "success"
