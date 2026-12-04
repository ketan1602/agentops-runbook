# Runbook: tool_storm

**Symptom in lending:** each application makes many bureau calls, so cost and latency rise even
though every run completes and returns a valid decision.

**Why standard monitoring misses it:** the run succeeds and the output is valid. Latency rises
only when the loop is long enough to cross the p99 threshold.

**Detector:** none of the three AgentOps SLOs fires on this mode alone, because the decisions
themselves are unchanged. The signal is `bureau_calls` per application, which the study records
per run. Alert on it directly.

**Response:**
1. Look for a loop in `pull_bureau`: repeated calls with the same `applicant_id`.
2. Cap the number of bureau calls per application and fail fast above the cap.
3. Confirm with the bureau vendor's invoice per applicant.

**Verify recovery:** `mean_bureau_calls` returns to one per attempt.
