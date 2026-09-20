# Runbook: Goal Drift Failure Mode

## Detection
- **SLO triggered:** `intent_fidelity` < 0.95
- **Signal:** Runs complete but outputs have `decision="unknown"` or `risk_score=-1`
- **Standard monitoring:** 100% success rate, no errors, no latency spike — missed entirely

## Root Cause
The model's outputs no longer match the required goal schema.
Common causes: prompt injection, model version change, context window overflow.

## Immediate Response
1. Sample 10 recent outputs and inspect `decision` and `risk_score` fields.
2. Roll back to the last known-good model version if version changed recently.
3. Escalate to agent author if prompt injection is suspected.

## Investigation Steps
1. Check when `intent_fidelity` first dropped below 0.95.
2. Review system prompt hash in audit events for unexpected changes.
3. Compare token lengths — context overflow causes mid-stream truncation.

## Resolution
- Restore system prompt to the approved version from the prompt registry.
- Add output validation with Pydantic strict mode at the node level.
- Validate model version on harness startup.

## Prevention
- SLO alert at `intent_fidelity` < 0.95 with 20-run rolling window.
- Hash the system prompt and alert on change.
