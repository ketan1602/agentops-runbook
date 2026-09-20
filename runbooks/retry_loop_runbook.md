# Runbook: Retry Loop Failure Mode

## Detection
- **SLO triggered:** `goal_completion_rate` < 0.98
- **Signal:** 30%+ of runs fail with `RateLimitError` after max retries
- **Standard monitoring:** CPU/memory/HTTP error rate shows green — missed entirely

## Root Cause
Agent enters exponential backoff retry loops due to upstream rate limiting.
The harness exhausts retries and marks runs failed.

## Immediate Response
1. Check `ANTHROPIC_API_KEY` usage dashboard for quota consumption.
2. Reduce concurrent agent runs or add per-agent rate throttle.
3. Page on-call if `goal_completion_rate` drops below 0.50.

## Investigation Steps
1. Query audit events for `error_type=RateLimitError`.
2. Check retry_attempts distribution in HarnessResult audit log.
3. Identify time-of-day pattern — batch jobs competing with interactive agents?

## Resolution
- Add request queuing with adaptive concurrency limits.
- Request quota increase from API provider.
- Add circuit breaker to suspend non-critical agent runs.

## Prevention
- SLO alert at `goal_completion_rate` < 0.98 with 5-min evaluation window.
- Emit `retry_attempts` histogram metric for trend analysis.
