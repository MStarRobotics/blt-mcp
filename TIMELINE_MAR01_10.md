# BLT-MCP Timeline (March 1 - March 10)

This timeline captures a focused delivery plan for the BLT-MCP prototype work.

## March 1
- Finalize project scaffold and dependency strategy.
- Define MCP resource/tool/prompt scope.

## March 2
- Implement base server bootstrap and stdio transport flow.
- Add core request routing structure.

## March 3
- Implement BLT API client with async request handling.
- Add structured error mapping and retry scaffolding.

## March 4
- Implement resources layer (`blt://` URIs) and URI parameter parsing.
- Add pagination and response envelopes.

## March 5
- Implement tools layer with input validation.
- Add destructive/read operation annotations.

## March 6
- Implement prompts layer with reusable templates.
- Add prompt rendering argument handling.

## March 7
- Add HTTP/SSE transport support and health/capabilities endpoints.
- Harden request auth handling for HTTP entry points.

## March 8
- Add idempotency storage for destructive tool replay protection.
- Wire centralized runtime configuration.

## March 9
- Expand test coverage across auth/resources/tools/prompts/workflows.
- Stabilize deterministic behavior in test fixtures.

## March 10
- Final documentation pass (README, architecture, deployment, integrations).
- Prepare mentor output and outreach packet for review.
