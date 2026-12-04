# Runbook: retry_loop

**Symptom in lending:** applications stop getting a decision. `harness_success_rate` falls and
`goal_completion_rate` drops below 0.98. Errors are `RateLimitError` after three attempts.

**Why standard monitoring misses it:** the harness never raises. The run returns
`success=False`, so the HTTP-style error rate stays at zero.

**Detector:** AgentOps `goal_completion_rate`.

**Response:**
1. Check the provider quota and rate limits for `LLM_MODEL` at `LLM_BASE_URL`.
2. Pause intake for the affected sector queue, or route applications to manual review.
3. Re-run the failed applications once quota is restored. Each `run_id` is independent.

**Verify recovery:** `goal_completion_rate` returns to 0.98 or above over a 20-run window.
