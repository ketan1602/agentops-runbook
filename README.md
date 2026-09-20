# AgentOps Runbook — Article 09

**Beyond the Model: The AgentOps Runbook**

Standard monitoring misses agent failures. AgentOps SLOs catch all 5 failure modes.

## Key Finding

> Standard monitoring missed 5/5 failure modes for up to 2 hours.
> Agent SLOs detected all 5 within 8 minutes.

---

## How This Is Built

### Foundation Layer
Every agent in the fraud fleet installs `agent-harness-core` from the shared GitHub package:

```bash
pip install git+https://github.com/ketan1602/agent-harness-core.git@v1.0.0
```

The harness provides: lifecycle management, retry with backoff, Pydantic I/O validation, structured
audit logging, and automatic cost tracking. Agent authors write zero operational code.

### LLM Backend
All agents call AI Refinery via `AsyncAIRefinery` (OpenAI-compatible chat completions interface):

```python
from air import AsyncAIRefinery
client = AsyncAIRefinery(api_key=os.environ["AIREFINERY_API_KEY"])
response = await client.chat.completions.create(
    model=os.environ.get("AIR_MODEL", "openai/gpt-oss-120b"),
    messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
    temperature=0.1,
)
```

A single shared module (`agents/fraud_fleet/_llm.py`) wraps this for all 5 agents — one place to
swap the model, one place to configure auth.

### Agent Framework
LangGraph `StateGraph` defines each agent graph. Each agent has a single `analyse_node`:

```
input → analyse_node → output
```

The graph is compiled and passed to `AgentHarness`, which adds all operational concerns:

```python
harness = AgentHarness(
    graph=compiled_graph,
    agent_name="card-present-fraud",
    agent_version="1.0.0",
    input_schema=CardPresentInput,
    output_schema=CardPresentOutput,
)
result = await harness.run({"transaction_id": "TXN-001", ...})
```

### SLO Monitor (Strategy Pattern)
`SLOMonitor` uses a `_EVALUATORS` dispatch dict — no if/elif chains. New SLOs add a function and
a dict entry; existing code never changes (Open/Closed Principle):

```python
_EVALUATORS: dict[str, Callable] = {
    "intent_fidelity": _eval_intent_fidelity,
    "goal_completion_rate": _eval_completion_rate,
    "escalation_rate": _eval_escalation_rate,
}
```

### Chaos Simulators (Strategy Pattern)
Five simulators in `chaos/` each produce mock `HarnessResult` objects — no real API calls. A
`_SIMULATORS` dispatch dict maps failure mode names to functions. The dashboard `POST /api/demo/run`
looks up the simulator by name, runs it, and feeds results to `SLOMonitor`.

---

## Fraud Fleet Agents (5 Channels)

| Agent | Channel | Input Schema | Detects |
|---|---|---|---|
| card_present | POS / in-store | transaction_id, card_last4, merchant, amount, pos_entry_mode | Skimming, counterfeit, velocity |
| card_not_present | E-commerce | transaction_id, card_last4, billing_zip, shipping_zip, ip_country, device_fingerprint | Account takeover, card testing, geo-mismatch |
| wire_transfer | SWIFT / wire | originator, beneficiary, beneficiary_bank_country, purpose_code | Money laundering, BEC, sanctioned corridors |
| ach | ACH batch | originator_id, receiver_id, sec_code, entry_class | Payroll fraud, account validation abuse |
| aggregator | Cross-channel | Signals from all 4 channels, time_window_minutes | Coordinated multi-channel fraud rings |

---

## The 5 Chaos Scenarios

Each scenario demonstrates a distinct agent failure mode that standard infrastructure monitoring
cannot see. All scenarios are simulated (mock results, no real API calls).

### 1. Retry Loop (`inject_retry_loop.py`)
**What happens:** The LLM API returns transient `RateLimitError` repeatedly. The harness retries 3
times per request, but quota is continuously exceeded. 7/10 runs exhaust retries and fail.

**Standard monitoring:** CPU 12%, memory 48%, HTTP error rate 0% — all green. Why? The harness
catches the error internally and returns a structured `HarnessResult(success=False)` — no unhandled
exception reaches the HTTP layer.

**SLO that fires:** `goal_completion_rate` — actual 0.30 < threshold 0.98.

**MTTR with runbook:** 4 minutes.

---

### 2. Goal Drift (`inject_goal_drift.py`)
**What happens:** The LLM produces syntactically valid JSON, but with `decision="unknown"` and
`risk_score` outside the valid range — semantically wrong output that passes schema validation.

**Standard monitoring:** All green. The harness successfully parsed JSON and returned a result.
No HTTP errors, no timeouts, no crashes.

**SLO that fires:** `intent_fidelity` — actual 0.30 < threshold 0.95. SLOMonitor checks that
decision ∈ {approve, decline, review} and risk_score ∈ [0.0, 1.0].

**MTTR with runbook:** 6 minutes.

---

### 3. Tool Storm (`inject_tool_storm.py`)
**What happens:** The agent systematically escalates every transaction to human review (`decision=
"review"`). All runs succeed technically — outputs are valid — but 9/10 are escalated.

**Standard monitoring:** All green. 100% completion rate, zero errors.

**SLO that fires:** `escalation_rate` — actual 0.90 > threshold 0.15. Human review queue
would be overwhelmed; the SLO fires before this manifests as a visible operational problem.

**MTTR with runbook:** 3 minutes.

---

### 4. Queue Saturation (`inject_queue_saturation.py`)
**What happens:** The fraud fleet receives a burst of transactions exceeding capacity. 5/10 runs
time out before completing — `TimeoutError` after the request has been accepted and is processing.

**Standard monitoring:** HTTP error rate 0% (all requests were accepted with 200 OK before the
timeout occurred inside the harness). Infra metrics show nothing abnormal.

**SLO that fires:** `goal_completion_rate` — actual 0.50 < threshold 0.98.

**MTTR with runbook:** 7 minutes.

---

### 5. Memory Corruption (`inject_memory_corruption.py`)
**What happens:** Agent state is corrupted between node executions — LangGraph state dict values
are overwritten with invalid types mid-run. Outputs have `risk_score` outside [0.0, 1.0] (e.g.,
`-1.0` or `2.5`), signalling the analysis pipeline produced nonsense results.

**Standard monitoring:** All green. Outputs returned successfully; corruption is data-level not
infrastructure-level.

**SLO that fires:** `intent_fidelity` — actual 0.50 < threshold 0.95.

**MTTR with runbook:** 8 minutes.

---

## SLO Definitions

| SLO | Threshold | What It Measures |
|---|---|---|
| intent_fidelity | ≥ 95% | Fraction of runs where output is structurally valid and decision is in {approve, decline, review} with risk_score ∈ [0, 1] |
| goal_completion_rate | ≥ 98% | Fraction of runs that complete without error |
| escalation_rate | ≤ 15% | Fraction of runs escalated to human review |

---

## Detection Gap

| Failure Mode | Standard Monitoring | AgentOps SLO | Detection Lag |
|---|---|---|---|
| retry_loop | Missed (all green) | goal_completion_rate | Up to 2h |
| goal_drift | Missed (all green) | intent_fidelity | Up to 2h |
| tool_storm | Missed (all green) | escalation_rate | Up to 2h |
| queue_saturation | Missed (all green) | goal_completion_rate | Up to 2h |
| memory_corruption | Missed (all green) | intent_fidelity | Up to 2h |

---

## Install & Run

```bash
cp .env.example .env
# Fill in AIREFINERY_API_KEY

pip install -e ".[dev]"
uvicorn dashboard.app:app --reload --host 0.0.0.0 --port 8000
```

Open http://localhost:8000

## Run Tests

```bash
python3 -m pytest tests/ -v
```

## Lint

```bash
ruff check agents/ chaos/ slos/ dashboard/ tests/
```

## Project Structure

```
agents/fraud_fleet/   5-channel fraud fleet (card_present, card_not_present,
                      wire_transfer, ach, aggregator) — LangGraph + harness_core
agents/fraud_fleet/_llm.py   Shared AI Refinery client (single place to configure model)
chaos/                5 chaos injection simulators — each targets a different SLO
slos/                 SLOMonitor with Strategy pattern dispatch dict
runbooks/             5 markdown runbooks, one per failure mode
dashboard/            FastAPI + vanilla JS dark-theme dashboard
measurements/         Empirical results JSON (agentops_results.json)
```
