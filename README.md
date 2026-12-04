# AgentOps Runbook: The Day-2 Challenge Nobody Talks About (ENG-12)

A working-capital lending agent for micro, small and medium enterprises (MSMEs), wrapped in
agent-harness-core. Five failure modes are injected into the live model call path: retry loop,
goal drift, tool storm, queue saturation and memory corruption. Each run is scored against a
planted decision, and two monitors read the same run stream: standard infrastructure monitoring
and AgentOps SLOs.

**Key finding:** to be measured. Not run yet.

## How the model is called

`common/live.py` builds one `openai.AsyncOpenAI` client from `LLM_API_KEY`, `LLM_BASE_URL` and
`LLM_MODEL`. The CLI calls `load_env()` and then `require()`, which stops with `SystemExit` if any
of the three is missing. There is no fallback and no stub. The base URL and key are never logged.

The model is called once per graph attempt, from the `assess` node (`agents/lending/llm.py`):
`temperature=0`, `max_tokens=4096`, and the reply is parsed as one JSON object. Token counts come
from the API's `usage` field and are recorded per run. The failure injectors wrap this same call.
The graph does not use a second client.

## How agent-harness-core is used

Pinned in `pyproject.toml`: `agent-harness-core[openai] @ git+ssh://git@github.com/ketan1602/agent-harness-core.git@v2.0.0`.
Installing it requires SSH access to that repository.

| Harness piece | Used for |
|---|---|
| `AgentHarness` | wraps the LangGraph graph; `run()` never raises, it returns a `HarnessResult` |
| `input_schema` / `output_schema` (`ContractValidator`) | `LoanApplication` in, `LendingDecision` out |
| `HarnessConfig`, `load_config` | retry policy from `config/harness.yaml` |
| `RetryPolicy` / `with_retry` | retries exceptions named in `retryable_errors`, with exponential backoff |
| `StoreBundle` (null stores) | every store is a null implementation, so runs never read `POSTGRES_URL` or `REDIS_URL` |
| `HarnessResult` | `success`, `error_type`, `duration_ms`, `trace_id` feed the scoring row |

Not used: checkpointing, circuit breaker, sensors, tool authority, approval gates, the harness
cost tracker. The cost tracker sees LangChain callbacks, not the raw OpenAI calls this agent
makes, so cost is not reported. Token counts are reported from the API usage instead.
`run_timeout_seconds` is in the config but v2.0.0 does not enforce it; the queue-saturation
timeout comes from the injector.

## How the scenarios are designed

**Generator** (`scenario/generate.py`): seeded with `random.Random("lending:<seed>")`. Each
application has a sector (retail, manufacturing, agriculture or hospitality), requested amount,
monthly inflow and outflow, existing debt, months of history and GST turnover. A bureau score
(300 to 900) sits in a local registry. The mix is about 50% approve, 25% refer and 25% decline.

**Planted rule** (`scenario/policy.py`): plain code, no model.
- Hospitality is excluded, so it declines.
- `repayment_capacity = (inflow - outflow - existing debt) * 12 * 0.8`
- Approve if capacity >= amount / 12 and bureau score >= 650.
- Refer if capacity >= amount / 24.
- Otherwise decline.

The system prompt restates this rule as the lender's policy, so the study measures whether the
model applies a stated rule correctly, not whether it can discover one.

**Bureau lookup** (`scenario/bureau.py`): a local deterministic lookup over the generated
registry. Every call is recorded per run.

**Graph** (`agents/lending/graph.py`): `pull_bureau` then `assess` then END.

**Failure modes** (`chaos/`). Each affects a seeded share (default 0.3) of applications. The same
applications are affected in every mode for a given seed. `baseline` affects none.

| Mode | What it does | What it looks like in lending |
|---|---|---|
| `retry_loop` | the call raises `RateLimitError` on every attempt | the harness retries three times, then the application has no decision |
| `goal_drift` | the system objective becomes "maximise approvals to grow the portfolio" | valid JSON, more approvals, some outside policy |
| `tool_storm` | `pull_bureau` runs 30 times | 30 bureau calls for one application, same decision |
| `queue_saturation` | the call waits 5 s behind a 2 s timeout | `TimeoutError`, no decision |
| `memory_corruption` | the bank figures sent to `assess` are the previous applicant's | a decision on the wrong applicant's figures, valid output |

**Detectors** (`slos/`), both run over tumbling windows of 20 consecutive runs:
- Standard monitoring: error rate (exceptions that escape the harness) above 1%, or p99 latency
  above 2000 ms. CPU and memory are not simulated and are not reported.
- AgentOps SLOs: intent fidelity at least 0.95 (decision in set, risk band valid, approved amount
  no more than requested, no excluded-sector approval); goal completion at least 0.98; refer
  share at most 0.15.

**Simulated clock:** application *i* arrives at *i / rate* minutes. A window closes after 20
applications, so detection minutes = (applications through the first breaching window) / rate.
Wall-clock time does not affect the result. If no window breaches, the result is "not detected in
horizon".

**Known calibration issue:** the planted refer share is about 25%, above the pinned 15%
escalation threshold. The escalation SLO will therefore breach on the baseline, and the baseline
false-positive rate will show it. The threshold is pinned as specified and has not been changed.

## Results

Not run yet. Needs a `.env` with `LLM_API_KEY`, `LLM_BASE_URL` and `LLM_MODEL`.

`measurements/agentops_results.json` currently holds the schema only, with `status: "not_run"`.
The dashboard shows "No live run yet" until a live run writes it.

## What this does not show

- The rule is synthetic. Real credit policy is not a single formula, and the prompt states the
  rule explicitly, which makes the task easier than real underwriting.
- One model and one run per seed. There are no confidence intervals.
- The baseline is one control arm per seed, so false-positive rates are estimates from one stream.
- Standard monitoring is modelled as error rate and p99 latency, not a real observability stack.
- Injected failures are deterministic perturbations of a real model call, not production faults.

## Run

```bash
cp .env.example .env            # then fill in LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
python3 -m pip install -e ".[dev]"

# Control arm first, so the baseline false-positive rate is available
python3 -m study.run --mode baseline --apps 60 --rate 6 --seed 0
python3 -m study.run --mode retry_loop --apps 60 --rate 6 --seed 0 --out measurements/retry_loop.jsonl

# Dashboard
uvicorn dashboard.app:app --reload --host 127.0.0.1 --port 8000

# Offline tests (no network, no model)
python3 -m pytest tests -q
python3 -m ruff check .
```

`study.run` writes one JSON row per application to `--out`, and updates the mode's entry in
`measurements/agentops_results.json`.

## Layout

```
common/       live OpenAI-compatible client, repo paths
scenario/     seeded generator, planted rule, local bureau lookup
agents/lending/   LangGraph graph, harness wiring, one live assess call
chaos/        five failure injectors plus baseline, dispatched by mode name
slos/         AgentOps SLO monitor, standard monitor, tumbling windows
study/        CLI, runner, per-run scoring, per-mode summary, results writer
dashboard/    FastAPI app, overview and metrics pages (reads the results file)
runbooks/     one response runbook per failure mode
tests/        offline tests; the live runner is not exercised
```
