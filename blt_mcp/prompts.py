"""
MCP Prompts
===========
Reusable prompt templates for AI agents working with OWASP BLT.
Prompts turn BLT data into structured AI-ready task descriptions.
"""

from mcp.types import (
    GetPromptResult,
    Prompt,
    PromptArgument,
    PromptMessage,
    TextContent,
)


PROMPT_DEFINITIONS: list[Prompt] = [

    Prompt(
        name="triage_vulnerability",
        description=(
            "Given a BLT issue, produce a structured triage report "
            "with severity, impact, and remediation steps."
        ),
        arguments=[
            PromptArgument(
                name="issue_id",
                description="The BLT issue ID to triage",
                required=True,
            ),
            PromptArgument(
                name="issue_description",
                description="Full description of the vulnerability",
                required=True,
            ),
            PromptArgument(
                name="affected_url",
                description="URL of the affected resource",
                required=False,
            ),
        ],
    ),

    Prompt(
        name="plan_remediation",
        description=(
            "Given a triaged BLT issue, generate a step-by-step remediation plan "
            "aligned with OWASP Top 10 guidance."
        ),
        arguments=[
            PromptArgument(name="issue_id", description="BLT issue ID", required=True),
            PromptArgument(name="severity", description="Severity level", required=True),
            PromptArgument(name="label", description="Issue category label", required=True),
            PromptArgument(
                name="description",
                description="Issue description",
                required=True,
            ),
        ],
    ),

    Prompt(
        name="review_contribution",
        description=(
            "Evaluate a BLT contributor's recent activity and suggest "
            "how many BACON tokens they should receive."
        ),
        arguments=[
            PromptArgument(name="username", description="BLT username", required=True),
            PromptArgument(
                name="issues_submitted",
                description="Number of issues submitted",
                required=True,
            ),
            PromptArgument(
                name="issues_resolved",
                description="Number of issues resolved",
                required=True,
            ),
        ],
    ),

    Prompt(
        name="generate_security_report",
        description=(
            "Summarise all open BLT issues for a given project into "
            "an executive security report."
        ),
        arguments=[
            PromptArgument(
                name="project_name",
                description="Name of the BLT project / organisation",
                required=True,
            ),
            PromptArgument(
                name="open_issue_count",
                description="Number of open issues",
                required=True,
            ),
            PromptArgument(
                name="critical_count",
                description="Number of critical severity issues",
                required=True,
            ),
        ],
    ),

    Prompt(
        name="onboard_contributor",
        description="Generate a personalised onboarding guide for a new BLT contributor.",
        arguments=[
            PromptArgument(name="username", description="New contributor username", required=True),
            PromptArgument(
                name="interests",
                description="Security areas of interest (e.g. XSS, SQLi, CSRF)",
                required=False,
            ),
        ],
    ),
]


def render_prompt(name: str, args: dict[str, str]) -> GetPromptResult:
    """Render a named prompt template and return a GetPromptResult."""
    renderers = {
        "triage_vulnerability":    _triage_vulnerability,
        "plan_remediation":        _plan_remediation,
        "review_contribution":     _review_contribution,
        "generate_security_report": _security_report,
        "onboard_contributor":     _onboard_contributor,
    }
    if name not in renderers:
        raise ValueError(f"Unknown prompt: {name!r}")
    return renderers[name](args)


# ── Renderers ─────────────────────────────────────────────────────────────────

def _triage_vulnerability(args: dict) -> GetPromptResult:
    issue_id = args.get("issue_id", "unknown")
    description = args.get("issue_description", "")
    url = args.get("affected_url", "not provided")

    text = f"""You are a security triage expert reviewing a bug report on OWASP BLT.

**Issue ID:** {issue_id}
**Affected URL:** {url}
**Description:**
{description}

Please produce a structured triage report in the following format:

1. **Severity**: [CRITICAL / HIGH / MEDIUM / LOW / INFO]
2. **OWASP Category**: Which OWASP Top 10 category does this fall under?
3. **Impact Summary**: 2–3 sentences on potential impact.
4. **Exploitability**: How easily could an attacker exploit this?
5. **Recommended Actions**: Bullet list of immediate next steps.
6. **BACON Reward Suggestion**: Suggested token reward if this is a valid find.

Be concise, technical, and actionable."""

    return GetPromptResult(
        description=f"Triage report for BLT issue #{issue_id}",
        messages=[
            PromptMessage(role="user", content=TextContent(type="text", text=text))
        ],
    )


def _plan_remediation(args: dict) -> GetPromptResult:
    issue_id = args.get("issue_id", "unknown")
    severity = args.get("severity", "UNKNOWN")
    label = args.get("label", "general")
    description = args.get("description", "")

    text = f"""You are a secure coding advisor helping remediate a {severity} severity vulnerability.

**BLT Issue #{issue_id}**
**Category:** {label}
**Description:**
{description}

Produce a step-by-step remediation plan following OWASP best practices:

1. **Immediate mitigation** (can be applied in < 1 hour)
2. **Short-term fix** (proper code-level fix with example)
3. **Long-term hardening** (architecture/process improvements)
4. **Testing checklist** (how to verify the fix is complete)
5. **OWASP references** (link to relevant OWASP cheat sheets)

Format each step clearly so a developer can follow it without security expertise."""

    return GetPromptResult(
        description=f"Remediation plan for issue #{issue_id}",
        messages=[
            PromptMessage(role="user", content=TextContent(type="text", text=text))
        ],
    )


def _review_contribution(args: dict) -> GetPromptResult:
    username = args.get("username", "unknown")
    submitted = args.get("issues_submitted", "0")
    resolved = args.get("issues_resolved", "0")

    text = f"""You are a BACON reward reviewer for OWASP BLT.

**Contributor:** {username}
**Issues submitted:** {submitted}
**Issues resolved:** {resolved}

Evaluate this contributor's activity and recommend:
1. Total BACON tokens to award this period (justify the amount)
2. Badge tier: [Beginner / Intermediate / Advanced / Expert]
3. Personal note to include with the reward notification
4. Suggested next contribution areas to grow their skills

Keep the tone encouraging but grounded in the actual metrics."""

    return GetPromptResult(
        description=f"Contribution review for {username}",
        messages=[
            PromptMessage(role="user", content=TextContent(type="text", text=text))
        ],
    )


def _security_report(args: dict) -> GetPromptResult:
    project = args.get("project_name", "Unknown Project")
    total = args.get("open_issue_count", "0")
    critical = args.get("critical_count", "0")

    text = f"""You are writing an executive security summary for {project}.

**Open issues:** {total}
**Critical severity:** {critical}

Write a concise (< 300 words) executive security report covering:
1. Overall security posture (good/fair/poor) with one-line justification
2. Top 3 risk areas based on the issue distribution
3. Recommended priority actions for the next sprint
4. Progress trend (frame positively if critical count is low)

Use clear, non-technical language suitable for a CISO or VP Engineering."""

    return GetPromptResult(
        description=f"Security report for {project}",
        messages=[
            PromptMessage(role="user", content=TextContent(type="text", text=text))
        ],
    )


def _onboard_contributor(args: dict) -> GetPromptResult:
    username = args.get("username", "new contributor")
    interests = args.get("interests", "general web security")

    text = f"""Welcome {username} to OWASP BLT!

Their security interests: {interests}

Write a personalised onboarding guide covering:
1. How to find their first bug to report (tailored to their interests)
2. The 3 most important BLT contribution rules to follow
3. How BACON tokens are earned and what they can be redeemed for
4. Which BLT Slack channels to join first
5. A suggested first week plan (day by day)

Keep it friendly, practical, and under 400 words."""

    return GetPromptResult(
        description=f"Onboarding guide for {username}",
        messages=[
            PromptMessage(role="user", content=TextContent(type="text", text=text))
        ],
    )
