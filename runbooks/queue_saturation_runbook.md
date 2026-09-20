# Runbook: Queue Saturation Failure Mode

## Detection
- **SLO triggered:** `goal_completion_rate` < 0.98
- **Signal:** 50%+ of runs fail with `APITimeoutError` after 120s
- **Standard monitoring:** P99 latency shows 145ms (completed requests only) — missed entirely

## Root Cause
The agent queue is saturated; requests time out waiting for capacity.
Standard P99 latency only measures completed requests, hiding the true failure rate.

## Immediate Response
1. Check queue depth and agent concurrency settings.
2. Shed non-critical load (batch jobs, reporting agents) to free capacity.
3. Page on-call if more than 3 consecutive evaluation windows breach SLO.

## Investigation Steps
1. Plot `duration_ms` for failed runs — all near 120,000ms confirms timeout.
2. Compare agent run start times — clustering indicates queue saturation.
3. Check whether a new batch job started around the same time.

## Resolution
- Increase agent worker pool or reduce batch job concurrency.
- Implement priority queuing: real-time fraud > batch analytics.
- Add queue depth metric and alert at 80% capacity.

## Prevention
- SLO alert at `goal_completion_rate` < 0.98 with 10-run rolling window.
- Emit queue depth gauge and agent concurrency counter.
