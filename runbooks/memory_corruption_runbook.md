# Runbook: memory_corruption

**Symptom in lending:** an applicant receives a decision built on another applicant's bank
figures. The output is valid, so nothing looks wrong on its face.

**Why standard monitoring misses it:** no error, no timeout, normal latency.

**Detector:** AgentOps `intent_fidelity` catches only out-of-policy output. A decision made on
the wrong applicant's figures can still be in policy, so this failure is found by the planted
truth in the study, and in production by reconciling decisions with the applicant's own bank
statements.

**Response:**
1. Find the shared cache or memory slot that holds the bank figures between applications.
2. Key the cache by `application_id`, and clear it at the end of each run.
3. Re-decide applications processed since the fault, using their own figures.

**Verify recovery:** a reconciliation sample of recent decisions matches the planted rule.
