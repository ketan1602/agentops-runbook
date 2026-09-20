# Runbook: Memory Corruption Failure Mode

## Detection
- **SLO triggered:** `intent_fidelity` < 0.95
- **Signal:** Runs complete; half have `risk_score` outside [0.0, 1.0]
- **Standard monitoring:** 100% success rate, normal latency and cost — missed entirely

## Root Cause
Agent state is corrupted mid-run: numeric fields contain values outside valid bounds.
Common causes: floating-point serialisation error, schema migration without migration script.

## Immediate Response
1. Validate risk_score bounds on all outputs from the past 30 minutes.
2. Halt writes to downstream fraud decision systems until resolved.
3. Page the agent author — this is a data integrity incident.

## Investigation Steps
1. Check when corrupted outputs first appeared.
2. Inspect raw LLM output (before Pydantic parsing) in audit events.
3. Review any recent changes to output schemas or state serialisation code.

## Resolution
- Add strict Pydantic Field validators (`ge=0.0, le=1.0`) on `risk_score`.
- Add post-node output validation assertion in the graph.
- Replay failed runs through fixed schema once root cause confirmed.

## Prevention
- SLO alert at `intent_fidelity` < 0.95 with 20-run rolling window.
- Add schema hash validation on each deploy to catch drift early.
