# BLT-MCP Mentor Outreach Pack

## 1) Verified Contacts (Publicly Available)

From the OWASP GSoC 2026 BLT section, confirmed mentors are:

- Donnie Brown
- Ahmed ElSheikh
- Manikandan Chandran
- Rinkit Adhana
- Raj Gupta
- Vinamra Vaswani
- Carla Voorhees
- Jigyasu Rajput
- Rishab Kumar Jha
- Akshay Behl

Verified contact channels:

- BLT mentor coordination channel: OWASP Slack #project-blt
- Public leader email visible on official BLT project page: donnie.brown@owasp.org

Note: Other BLT mentor email addresses are not publicly listed in the BLT GSoC mentor section. Use #project-blt to reach all mentors and ask for preferred direct contact.

## 2) What to Send Mentors (Priority Order)

Send links first (best), and attach only 2-3 focused files.

Primary files to include in first email:

- [README.md](README.md) (high-level overview, quickstart, architecture links)
- [MENTOR_OUTPUT_PACKET.md](MENTOR_OUTPUT_PACKET.md) (mentor-facing summary)
- [MCP_Production_Readiness_Report.md](MCP_Production_Readiness_Report.md) (quality/security/production readiness)

Optional attachments for follow-up (only if requested):

- [ARCHITECTURE.md](ARCHITECTURE.md)
- [DEPLOYMENT.md](DEPLOYMENT.md)
- [INTEGRATIONS.md](INTEGRATIONS.md)
- [MENTOR_CHECKLIST.md](MENTOR_CHECKLIST.md)

Do not attach local runtime artifacts/caches (for example the idempotency sqlite file, virtual env, or cache folders).

## 3) Suggested Email Subjects

- BLT-MCP GSoC 2026: Production-ready prototype + mentor review request
- OWASP BLT-MCP contribution update: implementation, testing, and readiness report
- Request for mentor feedback: BLT-MCP hardening, CI, docs, and next milestones

## 4) Email Template (To Project Lead / Donnie)

Subject: BLT-MCP GSoC 2026: production-ready prototype and review request

Hello Donnie,

I hope you are doing well.

I am writing to share my latest BLT-MCP prototype progress and request your feedback before I prepare the final GSoC proposal refinement. I focused on delivering a production-minded implementation aligned with the BLT expected results (security/performance alignment, CI/testing, and strong documentation).

What is completed:
- MCP server with resources, tools, and prompts for BLT workflows.
- Transport support for stdio and HTTP/SSE.
- Security hardening: auth enforcement and safer operational defaults.
- Destructive operation safety: idempotency handling with persistent replay protection.
- CI and quality gates with passing test/lint checks.
- Documentation set covering architecture, deployment, integrations, and readiness report.

I would greatly value your review and any guidance on priority adjustments for mentor expectations.

Quick links:
- [README.md](README.md)
- [MENTOR_OUTPUT_PACKET.md](MENTOR_OUTPUT_PACKET.md)
- [MCP_Production_Readiness_Report.md](MCP_Production_Readiness_Report.md)

If helpful, I can also share a short demo walkthrough and a scoped next-iteration plan.

Thank you for your time and for mentoring BLT contributors.

Best regards,
<YOUR_NAME>
<YOUR_GITHUB_PROFILE>
<YOUR_OWASP_SLACK_HANDLE>

## 5) Email Template (To All BLT Mentors)

Subject: BLT-MCP update for mentor feedback (implementation + readiness packet)

Hello BLT Mentors,

I am contributing on the BLT-MCP GSoC track and wanted to share my current implementation for feedback.

I have prepared a production-oriented prototype with:
- MCP resources/tools/prompts aligned to BLT workflows
- stdio + HTTP/SSE support
- auth and safety hardening (including idempotency for destructive actions)
- CI/testing and documentation focused on maintainability

For quick review, I included:
- [README.md](README.md)
- [MENTOR_OUTPUT_PACKET.md](MENTOR_OUTPUT_PACKET.md)
- [MCP_Production_Readiness_Report.md](MCP_Production_Readiness_Report.md)

I would appreciate your guidance on:
- highest-priority gaps to close next
- expectations for proposal-level depth vs implementation breadth
- any preferred benchmarks for acceptance quality

Thank you for your time and support.

Best regards,
<YOUR_NAME>
<YOUR_GITHUB_PROFILE>
<YOUR_OWASP_SLACK_HANDLE>

## 6) Slack Intro Message (Short)

Hi mentors, I just shared my latest BLT-MCP implementation update for feedback. I focused on production readiness (security hardening, idempotency safety, CI/tests, and documentation). If possible, I would really appreciate guidance on the highest-priority next gaps to close. I can share a short demo + concise packet here.

## 7) Personalization Lines (Use 1-2 Per Message)

Use one line to make each email feel human and specific:

- I aligned my implementation directly to the BLT expected-results criteria from the GSoC page.
- I prioritized operational reliability so mentors can evaluate behavior, not only feature count.
- I intentionally documented trade-offs and known limitations to make feedback easier and concrete.
- I can adjust scope quickly based on mentor direction and submit a focused follow-up delta.

## 8) Sending Strategy (Recommended)

1. Send first to Donnie (email), include concise packet links.
2. Post short intro in #project-blt and ask mentors for preferred review channel.
3. If requested, send the expanded docs in follow-up (architecture/deployment/integrations).
4. After 48-72 hours, send a polite follow-up with one specific question (for example: "Which area should I prioritize next: auth model depth, protocol compliance breadth, or operational observability?").

## 9) Keep/Remove Before Sending

Keep:
- Evidence of tests/CI and production hardening
- Clear ask for mentor feedback
- Concise, low-friction review links

Remove:
- Overly broad claims without proof
- Long implementation internals in first outreach
- Unverified contact details or guessed personal emails
