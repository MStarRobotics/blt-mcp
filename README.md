# BLT-MCP Prototype (GSoC 2026)

Production-ready Model Context Protocol (MCP) server for OWASP BLT.

## What Mentors Can Verify Quickly

- MCP Resources, Tools, and Prompts are implemented.
- Real BLT API integration is used.
- Two transports are supported: `stdio` and HTTP/SSE.
- Structured error handling, retry, and rate limiting are implemented.
- Tests pass from the `tests` folder.

## One-Folder Architecture

Runtime code is now organized in a single package folder:

- `blt_mcp/`
  - `server.py`
  - `http_server.py`
  - `blt_client.py`
  - `resources.py`
  - `tools.py`
  - `prompts.py`
  - `auth.py`

Tests are in `tests/test_server.py`.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pytest pytest-asyncio httpx tenacity
python -m pytest tests -q
```

## Run the MCP Server

`stdio` mode:

```bash
python -m blt_mcp
```

HTTP/SSE mode:

```bash
MCP_TRANSPORT=http python -m blt_mcp
```

## Core MCP Surface

### Resources

- `blt://issues`
- `blt://issues/{id}`
- `blt://leaderboard`
- `blt://contributors`
- `blt://contributors/{username}`
- `blt://projects`
- `blt://projects/{id}`
- `blt://rewards`
- `blt://stats`
- `blt://hunts`
- `blt://hunts/{id}`
- `blt://ecosystem`
- `blt://api-endpoints`

### Tools

- `submit_issue`
- `update_issue_status`
- `add_comment`
- `award_bacon`
- `get_issues`
- `get_issue`
- `get_leaderboard`
- `get_contributor`
- `search_issues`
- `triage_issue`
- `get_platform_stats`

### Prompts

- `triage_vulnerability`
- `plan_remediation`
- `review_contribution`
- `generate_security_report`
- `onboard_contributor`

## Official Reference Links (Mentor-Facing)

### BLT and GSoC

- OWASP BLT org: [https://github.com/OWASP-BLT](https://github.com/OWASP-BLT)
- BLT main repo: [https://github.com/OWASP-BLT/BLT](https://github.com/OWASP-BLT/BLT)
- BLT live platform: [https://www.bugheist.com](https://www.bugheist.com)
- OWASP GSoC ideas page: [https://owasp.org/www-community/initiatives/gsoc/gsoc2026ideas](https://owasp.org/www-community/initiatives/gsoc/gsoc2026ideas)

## MCP and Protocol

- MCP docs: [https://modelcontextprotocol.io/docs](https://modelcontextprotocol.io/docs)
- MCP Python SDK: [https://github.com/modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk)
- JSON-RPC 2.0: [https://www.jsonrpc.org/specification](https://www.jsonrpc.org/specification)

### Security References

- OAuth token introspection (RFC 7662): [https://datatracker.ietf.org/doc/html/rfc7662](https://datatracker.ietf.org/doc/html/rfc7662)
- OWASP Top 10: [https://owasp.org/www-project-top-ten/](https://owasp.org/www-project-top-ten/)

### Project Lead and Community

- Donnie Brown (BLT Project Lead): [https://github.com/Donnie-Brown](https://github.com/Donnie-Brown)
- OWASP Slack: [https://owasp.slack.com](https://owasp.slack.com)
- Suggested channel: `#project-blt`

## Documentation in This Repo

- `ARCHITECTURE.md`
- `DEPLOYMENT.md`
- `INTEGRATIONS.md`
- `MENTOR_CHECKLIST.md`
- `MCP_Production_Readiness_Report.md`

## Current Validation Status

- Test status: `32 passed`
- Structure status: packaged in `blt_mcp/`
- Readiness: submission-ready prototype
