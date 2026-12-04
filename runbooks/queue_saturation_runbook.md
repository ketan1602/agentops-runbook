# Runbook: queue_saturation

**Symptom in lending:** model calls wait in a saturated queue and time out. Applications end
with `TimeoutError` and no decision.

**Why standard monitoring misses it:** the request was accepted before the timeout happened
inside the harness, so the edge error rate stays at zero.

**Detector:** AgentOps `goal_completion_rate`.

**Response:**
1. Check the model endpoint's queue depth and concurrency limits.
2. Reduce concurrent applications sent to the model, or add capacity.
3. Re-queue timed-out applications after the backlog clears.

**Verify recovery:** `harness_success_rate` returns to 0.98 or above.
