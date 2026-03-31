# BLT-MCP Integrations

This document maps BLT-MCP resources and tools to BLT ecosystem components.

## Resource mapping

| Resource URI | Primary source | Purpose |
|---|---|---|
| `blt://issues` | BLT | list issues with filtering and pagination |
| `blt://issues/{id}` | BLT | read one issue |
| `blt://leaderboard` | BLT / BLT-Rewards | ranking and BACON totals |
| `blt://contributors` | BLT | list contributor profiles |
| `blt://contributors/{username}` | BLT | read one contributor profile |
| `blt://projects` | BLT | list projects/organizations |
| `blt://projects/{id}` | BLT | read one project detail |
| `blt://rewards` | BLT-Rewards | reward transactions |
| `blt://stats` | BLT | platform-wide aggregate metrics |
| `blt://hunts` | BLT | list hunt/event records |
| `blt://hunts/{id}` | BLT | read one hunt/event record |
| `blt://ecosystem` | OWASP-BLT org repos | ecosystem context and links |
| `blt://api-endpoints` | BLT API docs | endpoint discovery/reference |

## Tool mapping

### Read tools

| Tool | Typical backend | Purpose |
|---|---|---|
| `get_issues` | issues endpoint | list issues |
| `get_issue` | issue detail endpoint | read one issue |
| `get_leaderboard` | leaderboard endpoint | read ranking data |
| `get_contributor` | contributor endpoint | read profile data |
| `search_issues` | search endpoint | keyword lookup |
| `triage_issue` | issue data + local logic | triage assistance |
| `get_platform_stats` | stats endpoint | aggregate metrics |

### Write tools

| Tool | Typical backend | Purpose |
|---|---|---|
| `submit_issue` | issue create endpoint | create issue |
| `update_issue_status` | issue update endpoint | transition issue state |
| `add_comment` | comments endpoint | add issue comment |
| `award_bacon` | rewards endpoint | grant BACON tokens |

## Prompt coverage

| Prompt | Main intent |
|---|---|
| `triage_vulnerability` | classify and prioritize vulnerabilities |
| `plan_remediation` | generate actionable remediation plans |
| `review_contribution` | evaluate contribution quality and fairness |
| `generate_security_report` | summarize security posture |
| `onboard_contributor` | guide new contributors through BLT workflow |

## Authentication expectations

- BLT-facing authentication uses `BLT_API_KEY`
- MCP client authentication can use `MCP_API_KEYS`
- write tools should be restricted to authorized callers

## Near-term integration backlog

1. durable idempotency for write operations
2. broader ecosystem resource coverage as APIs expand
3. per-tool observability for latency and error patterns
