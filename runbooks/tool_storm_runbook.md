# Runbook: Tool Storm Failure Mode

## Detection
- **SLO triggered:** `escalation_rate` > 0.15
- **Signal:** 90%+ of transactions escalated to human review
- **Standard monitoring:** All systems green, no errors or latency anomalies — missed entirely

## Root Cause
Agent calls excessive tools before reaching a decision, then escalates due to uncertainty.
Common causes: retrieval tool returning contradictory results, tool schema mismatch.

## Immediate Response
1. Check `token_usage` — tool storm runs will show 5–10× normal token counts.
2. Disable the tool causing contradictory results if identifiable.
3. Alert the human review queue — they will be overwhelmed.

## Investigation Steps
1. Inspect `audit_events` for tool call sequences on escalated runs.
2. Identify which tool is called most frequently in storm runs.
3. Check if a tool schema changed recently (new fields, renamed fields).

## Resolution
- Add max tool call limit per agent run (e.g., `max_tool_calls=5`).
- Fix the contradictory tool response or schema mismatch.
- Add tool call count to the `HarnessResult` summary.

## Prevention
- SLO alert at `escalation_rate` > 0.15 with 50-run rolling window.
- Emit `tool_calls_per_run` histogram metric.
