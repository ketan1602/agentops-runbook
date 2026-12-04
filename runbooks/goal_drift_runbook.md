# Runbook: goal_drift

**Symptom in lending:** decisions are valid JSON and in the allowed set, but approvals rise for
applications that fail the policy (for example, approvals with a repayment capacity below
`requested_amount / 12`, or any approval in the excluded sector).

**Why standard monitoring misses it:** the output parses and the call succeeds, so latency and
error rate are normal.

**Detector:** AgentOps `intent_fidelity`, which counts excluded-sector approvals and
`amount_approved` above `requested_amount`. Approvals below the capacity rule are caught only by
the planted-truth scoring used in the study, not by the live SLO.

**Response:**
1. Compare the system prompt in the deployed assess node against the policy text in
   `agents/lending/prompts.py`. A changed objective is the usual cause.
2. Roll back the prompt. Re-run a sample of recent applications through the planted rule.
3. Re-check approvals made since the change with a credit reviewer.

**Verify recovery:** `intent_fidelity` at or above 0.95 and approvals match the sample.
