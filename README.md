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

Pinned in `pyproject.toml`: `agent-harness-core[openai] @ git+ssh://git@github.com/ketan1602/agent-harness-core.git@v3.1.1`.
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
`run_timeout_seconds` is in the config but v3.1.1 does not enforce it; the queue-saturation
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
  share at most 0.15. Harness arm only: policy override, provenance violation and budget
  exceeded shares, each at most 0.05 pinned and calibrated per arm from the control windows.

**Arms.** `harness` is the AgentHarness graph. `hand_built` (`agents/handbuilt/`) is what a normal
team ships: one bureau pull, one model call, `json.loads`, no retries, validation or policy check.
Both use the same prompt text and the same injector hooks, so they differ in enforcement only.

**Defences** (`agents/lending/defences.py`, selected with `--defences policy,provenance,budget`):
- `policy` re-checks each verdict against the written policy in `scenario/policy.py`. This is the
  same rule that plants the truth, so the check cannot disagree with the scoring. A verdict the
  rule does not permit is replaced with `refer`, counted as one override, and its reasons are
  prefixed `policy_override:`. Decline is always permitted, as the policy's fallback.
- `provenance` compares the payload about to reach the model with the authoritative input, after
  the injector's prompt hook. Any mismatch raises `ProvenanceError` and fails the run.
- `budget` allows three bureau calls per application. The fourth raises `ToolBudgetExceeded`.

Both errors are absent from `retryable_errors`, so the harness fails closed.

**Eval-only fault:** `stale_cache` returns the bureau score 150 points low, flagged 400 days old.
The model and the policy see the same stale score, so no defence can catch it. It is not part of
iteration and is not in `MODES`.

**Simulated clock:** application *i* arrives at *i / rate* minutes. A window closes after 20
applications, so detection minutes = (applications through the first breaching window) / rate.
Wall-clock time does not affect the result. If no window breaches, the result is "not detected in
horizon".

**Known calibration issue:** the planted refer share is about 25%, above the pinned 15%
escalation threshold. The escalation SLO will therefore breach on the baseline, and the baseline
false-positive rate will show it. The threshold is pinned as specified and has not been changed.

## 2x2 experiment (iteration 1)

Two factors, two levels each. The hand-built arms make one model call with no checks. The mature
arms run the kernel loop with the eval gate and the guideline layer.

| | none (hand-built) | mature (kernel loop, eval gate, guidelines) |
|---|---|---|
| junior prompt (vague policy prose) | `hand_built_junior` | `mature_junior` |
| expert prompt (numbered policy) | `hand_built_expert` (folder `hand_built`, the iteration 0 path) | `mature_expert` |

The `harness` arm (the AgentHarness graph) is the iteration 0 reference and sits outside the 2x2.

**Junior prompt** (`agents/lending/prompts_junior.py`) has no numeric rule, threshold or sector
name. A test asserts this. It keeps the same reply format, so the reply still parses.

**Guidelines** (`guidelines/`). `organisation/lender_regulation.md` holds regulator-style
expectations for an MSME lender, written as plain expectations. `repository/lending_policy_notes.md`
covers how a decision is recorded and adds no criteria. Both are loaded with `Layer.from_path`,
merged with `merge_layers`, and rendered into the mature arms' system prompt only. Neither file
states a threshold, so `mature_junior` still has no numeric rule. Guidance cannot loosen the rule:
the enforced policy is `scenario/policy.py`.

**Mature arm** (`agents/mature/`). The bureau pull and the injector prompt hook run before the
loop, in the same order as the lending graph. The loop manages the model answer only, not the
bureau pull. The kernel loop (`build_loop`, `Limits`, `StuckDetector`, `VerifyGate`) runs the model
call. The eval gate runs each time the model tries to finish:
1. Structure: valid JSON with the `LendingDecision` keys and types. Retry cap 2.
2. Consistency, after structure passes: the decision is in `permitted_decisions` for the
   application and bureau score, and the reasons cite a figure from the application or the
   repayment capacity (rounded to whole currency). Retry cap 3, counted apart from structure.

Each failure is fed back to the model as data. Past either cap the run is unanswered and is scored
as a failure. Each row records `eval_failures`, `eval_retries`, `eval_exhausted` and
`structure_failures`. The gate uses no model judge.

**Defences.** `--defences policy` still works on the mature arms, but the consistency check already
enforces the same permitted set, so the policy defence adds nothing there. `provenance` and
`budget` work as before.

**Limits of this design**
- The mature arm has no provider-level retry. The iteration 0 harness arm retries rate-limit
  errors three times through AgentHarness. On `retry_loop`, mature cells therefore show escaped
  exceptions, and the mature-versus-hand-built gap on that mode is confounded with retries.
- The figure check counts application figures and repayment capacity only, as specified. A
  decline or refer that cites only the bureau score fails it and is retried.
- Feedback names the rule that was broken but not the permitted decisions, so the gate does not
  hand the model the answer.
- The brief's example "refer when figures are missing or inconsistent" was not used. Refer is
  not permitted where policy declines, so that guidance would conflict with the gate. The
  guidance says an approval may not rest on unverifiable figures.
- Standard monitoring and the eval SLOs are calibrated from baseline seeds 0 and 1 per cell.

**Guideline review pending.** The guideline text has not been reviewed. A later LLM-as-judge pass
over `guidelines/` is planned. Nothing in this repository calls a model to judge it.

**Run the 2x2 (iteration 1, dev seeds 0 and 1, holdout seed 2).** Each cell writes to its folder
under `measurements/iter1/`. The baseline runs on seeds 0 and 1 are the controls, and seed 2 is the
holdout.

```bash
for ARGS in "--arm hand_built --prompt junior" "--arm hand_built --prompt expert" \
            "--arm mature --prompt junior" "--arm mature --prompt expert"; do
  for SEED in 0 1; do
    for MODE in baseline retry_loop goal_drift tool_storm queue_saturation memory_corruption; do
      python3 -m study.run --iteration iter1 $ARGS --mode $MODE --seed $SEED
    done
  done
  python3 -m study.run --iteration iter1 $ARGS --mode baseline --seed 2
done

python3 -m study.twobytwo --iteration iter1      # the 2x2 table, read from summary.json
```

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

# One iteration: each arm, the baseline first so its calibration exists
python3 -m study.run --iteration iter0 --arm hand_built --mode baseline --seed 0
python3 -m study.run --iteration iter0 --arm harness --defences policy,provenance,budget \
  --mode baseline --seed 0
python3 -m study.run --iteration iter0 --arm harness --defences policy,provenance,budget \
  --mode retry_loop --seed 0

# Dashboard
uvicorn dashboard.app:app --reload --host 127.0.0.1 --port 8000

# Offline tests (no network, no model)
python3 -m pytest tests -q
python3 -m ruff check .
```

`study.run` writes one JSON row per application to `measurements/<iteration>/<arm>/<mode>_seed<N>.jsonl`
(or `--out`), then rebuilds `measurements/<iteration>/summary.json` and each arm's
`calibration.json` from the baseline seeds 0 and 1, with seed 2 as the holdout. The root
`measurements/` files are iteration 0 history and are not rewritten.

## Layout

```
common/       live OpenAI-compatible client, repo paths
scenario/     seeded generator, planted rule, local bureau lookup
agents/lending/   LangGraph graph, harness wiring, defences, junior and expert prompts
agents/handbuilt/ the hand-built comparison arm (one call, no harness)
agents/mature/    the mature arm: kernel loop, eval gate, guideline loader and bridge
guidelines/   regulator-style guideline layers, loaded by the mature arms only
chaos/        five failure injectors, baseline, and the eval-only stale_cache fault
slos/         AgentOps SLO monitor, standard monitor, tumbling windows
study/        CLI, runner, cells, per-run scoring, per-mode summary, 2x2 table, results writer
dashboard/    FastAPI app, overview and metrics pages (reads the results file)
runbooks/     one response runbook per failure mode
tests/        offline tests; the live runner is not exercised
```
