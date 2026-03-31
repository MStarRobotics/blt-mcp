# BLT-MCP Ecosystem Integrations

This document maps each MCP Resource and Tool to the BLT ecosystem projects they integrate with.

---

## Resources → BLT Projects

### Core Resources

| Resource | URI | BLT Project | Description |
|----------|-----|-------------|-------------|
| **Issues** | `blt://issues` | [BLT](https://github.com/OWASP-BLT/BLT) | All vulnerability reports; paginate with `?limit=20&offset=40` |
| **Issue Detail** | `blt://issues/{id}` | [BLT](https://github.com/OWASP-BLT/BLT) | Single issue with metadata, comments, history |
| **Leaderboard** | `blt://leaderboard` | [BLT](https://github.com/OWASP-BLT/BLT) | BACON token rankings; filter by month/year |
| **Contributors** | `blt://contributors` | [BLT](https://github.com/OWASP-BLT/BLT) | All contributor profiles; paginated |
| **Contributor Detail** | `blt://contributors/{username}` | [BLT](https://github.com/OWASP-BLT/BLT) | Single contributor stats, badges, history |
| **Projects** | `blt://projects` | [BLT](https://github.com/OWASP-BLT/BLT) | Organisations running bug bounty programs |
| **Project Detail** | `blt://projects/{id}` | [BLT](https://github.com/OWASP-BLT/BLT) | Organisation details, associated issues |

### Rewards & Incentives

| Resource | URI | BLT Project | Description |
|----------|-----|-------------|-------------|
| **Rewards** | `blt://rewards` | [BLT-Rewards](https://github.com/OWASP-BLT/BLT-Rewards) | BACON token transactions and balances |
| **Leaderboard** | `blt://leaderboard` | [BLT-Rewards](https://github.com/OWASP-BLT/BLT-Rewards) | Top earners ranked by BACON tokens |

### Events & Competitions

| Resource | URI | BLT Project | Description |
|----------|-----|-------------|-------------|
| **Hunts** | `blt://hunts` | [BLT](https://github.com/OWASP-BLT/BLT) | Bug bounty tournaments/events |
| **Hunt Detail** | `blt://hunts/{id}` | [BLT](https://github.com/OWASP-BLT/BLT) | Single hunt event, leaderboard, rules |

### Platform & Ecosystem

| Resource | URI | BLT Project | Description |
|----------|-----|-------------|-------------|
| **Stats** | `blt://stats` | [BLT](https://github.com/OWASP-BLT/BLT) | Aggregate metrics (total issues, users, payouts) |
| **Ecosystem** | `blt://ecosystem` | [All BLT repos](https://github.com/orgs/OWASP-BLT/repositories) | Integration info for Rewards, CLI, Flutter, Monitor, OWASP-Projects, Next |
| **API Endpoints** | `blt://api-endpoints` | [BLT-API](https://github.com/OWASP-BLT/BLT-API) | Reference docs for all public endpoints |

---

## Tools → BLT Projects

### Data Retrieval (Read-Only, Safe)

| Tool | Operation | BLT Project | API Endpoint |
|------|-----------|-------------|--------------|
| `get_issues` | `read` | [BLT](https://github.com/OWASP-BLT/BLT) | `GET /issues/` with filters |
| `get_issue` | `read` | [BLT](https://github.com/OWASP-BLT/BLT) | `GET /issues/{id}/` |
| `get_leaderboard` | `read` | [BLT-Rewards](https://github.com/OWASP-BLT/BLT-Rewards) | `GET /leaderboard/` |
| `get_contributor` | `read` | [BLT](https://github.com/OWASP-BLT/BLT) | `GET /contributors/{username}/` |
| `search_issues` | `read` | [BLT](https://github.com/OWASP-BLT/BLT) | `GET /issues/?search=...` |
| `get_platform_stats` | `read` | [BLT](https://github.com/OWASP-BLT/BLT) | `GET /stats/` |
| `triage_issue` | `read` | [BLT](https://github.com/OWASP-BLT/BLT) | `GET /issues/{id}/` + local heuristic |

### State-Modifying (Requires Auth)

| Tool | Operation | BLT Project | API Endpoint | Auth Level |
|------|-----------|-------------|--------------|------------|
| `submit_issue` | `destructive` | [BLT](https://github.com/OWASP-BLT/BLT) | `POST /issues/` | User (verified) |
| `update_issue_status` | `destructive` | [BLT](https://github.com/OWASP-BLT/BLT) | `PATCH /issues/{id}/` | Manager+ |
| `add_comment` | `destructive` | [BLT](https://github.com/OWASP-BLT/BLT) | `POST /issues/{id}/comments/` | User |
| `award_bacon` | `destructive` | [BLT-Rewards](https://github.com/OWASP-BLT/BLT-Rewards) | `POST /awards/` | Admin |

---

## Prompts → BLT Domain Knowledge

| Prompt | BLT Concepts | Useful For |
|--------|-------------|-----------|
| `triage_vulnerability` | OWASP Top 10, severity assessment, CWE | Assessing reported bugs with security context |
| `plan_remediation` | Fix strategies, OWASP guidance, timeline | Planning fixes aligned with security standards |
| `review_contribution` | BACON reward criteria, quality metrics | Evaluating contributor quality and fairness |
| `generate_security_report` | Executive summary, open issues, trends | Board-level reporting on security posture |
| `onboard_contributor` | BLT workflow, earning mechanics, rules | Guiding new contributors through platform |

---

## Authentication & API Keys

All integrations require:

| Component | Env Var | Type | Purpose |
|-----------|---------|------|---------|
| **BLT API** | `BLT_API_KEY` | Bearer Token | Django REST Framework Token Auth |
| **MCP Client** | `MCP_API_KEYS` | Custom Keys | MCP client validation (comma-separated) |
| **BLT Base URL** | `BLT_BASE_URL` | URL | Default: `https://www.bugheist.com` |

**Example Setup:**
```bash
export BLT_API_KEY="your-token-from-bugheist.com"
export MCP_API_KEYS="demo-key-123,prod-key-456"
export BLT_BASE_URL="https://www.bugheist.com"
```

---

## Future Integrations

These resources/tools are planned:

| Feature | BLT Repo | Status | Notes |
|---------|----------|--------|-------|
| **OWASP Projects** | [BLT-OWASP-Projects](https://github.com/OWASP-BLT/BLT-OWASP-Projects) | Planned | `blt://owasp-projects` resource |
| **Domain Monitoring** | [BLT-Monitor](https://github.com/OWASP-BLT/BLT-Monitor) | Planned | `monitor_domain` tool for website monitoring |
| **Domains** | [BLT](https://github.com/OWASP-BLT/BLT) | Planned | `blt://domains` resource for target websites |
| **CLI Integration** | [BLT-CLI](https://github.com/OWASP-BLT/BLT-CLI) | Research | MCP as backend for CLI commands |

---

## Quick Reference: Resource → Tool Flow

**Typical workflow for AI agents:**

1. **Discover issues**: `get /resources` → find `blt://issues`
2. **Fetch issues**: `read /resource?uri=blt://issues` → JSON data
3. **Analyze**: Use `triage_issue` tool with issue ID
4. **Act**: Use `submit_issue` or `add_comment` tools to modify state
5. **Track**: Monitor `blt://leaderboard` for impact (via `get_leaderboard`)

**Example prompt:**
> "Tell me about CRITICAL severity issues from blt://issues and suggest fixes using the triage_vulnerability prompt."

---

## Contributing

To add new BLT integrations:

1. Check [OWASP-BLT repos](https://github.com/orgs/OWASP-BLT/repositories) for API
2. Add resource/tool to [resources.py](resources.py) or [tools.py](tools.py)
3. Update BLT client method in [blt_client.py](blt_client.py)
4. Document in this file
5. Add tests in [test_server.py](test_server.py)

---

**Last Updated:** March 31, 2026  
**MCP Server Version:** 0.1.0  
**BLT API Version:** v1  
**Ecosystem Status:** 5 repos connected, 3 planned
