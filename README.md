# AgentOps Runbook: The Day-2 Challenge Nobody Talks About (ENG-12)

A working-capital lending agent for micro, small and medium enterprises (MSMEs), wrapped in
agent-harness-core. Five failure modes are injected into the live model call path: retry loop,
goal drift, tool storm, queue saturation and memory corruption. Each run is scored against a
planted decision, and two monitors read the same run stream: standard infrastructure monitoring
and AgentOps SLOs.

**Key finding:** see "Replicate" below for the commands that produce the tables.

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

**Guideline review.** An LLM judge (the endpoint's `gpt-oss-120b`) passed all five checks in one run, and
an independent Claude Opus reviewer passed the revised guidance after two corrections. A person who owns
the lending rules should still read it before publication.

**Run the 2x2:** see "Replicate", section 2.

## Results

Results are generated by running the experiments below. They are not committed: `measurements/` and
`writeup/` are git-ignored, so a clone starts with no results. Run the commands in "Replicate" to
regenerate every table. Each run writes its rows and rebuilds its summary, so the tables are
produced from the saved rows, not typed in.

Expect small differences between replications. The model is not deterministic, and each cell has
two or three seeds, so differences of a few percentage points are noise.

## What this does not show

- The rule is synthetic. Real credit policy is not a single formula, and the prompt states the
  rule explicitly, which makes the task easier than real underwriting.
- One model and one run per seed. There are no confidence intervals.
- The baseline is one control arm per seed, so false-positive rates are estimates from one stream.
- Standard monitoring is modelled as error rate and p99 latency, not a real observability stack.
- Injected failures are deterministic perturbations of a real model call, not production faults.

## Replicate

### 1. Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"    # installs agent-harness-core v3.1.1 over SSH from GitHub
cp .env.example .env                 # then fill in LLM_API_KEY, LLM_BASE_URL, LLM_MODEL
.venv/bin/python -m pytest tests -q  # offline, no model; expect 140 passing
.venv/bin/python -m ruff check .
```

The live runner refuses to start if any of the three `LLM_*` variables is empty. Nothing falls back to
a stub or a default model. The `.env` file is git-ignored. Never commit it.

A run makes roughly 60 to 120 live model calls per mode, depending on the experiment. Expect about
two to three minutes per 60-application run on a healthy endpoint. Each live call has a 120-second
timeout, which is set in `common/live.py`.

### 2. The incident experiments

Every incident run uses the same command shape. Run the baseline (the no-fault control) for a seed
before the fault modes for that seed, because calibration reads the baseline files.

```bash
# Iteration 0: hand-built agent and the harness without new controls
for SEED in 0 1 2; do
  .venv/bin/python -m study.run --iteration iter0 --arm hand_built --mode baseline --seed $SEED
  .venv/bin/python -m study.run --iteration iter0 --arm harness --mode baseline --seed $SEED
done
for SEED in 0 1; do for MODE in retry_loop goal_drift tool_storm queue_saturation memory_corruption; do
  .venv/bin/python -m study.run --iteration iter0 --arm hand_built --mode $MODE --seed $SEED
  .venv/bin/python -m study.run --iteration iter0 --arm harness --mode $MODE --seed $SEED
done; done
```

```bash
# Iteration 1: the 2x2 (hand-built and mature arms, junior and expert prompts)
for CELL in "--arm hand_built --prompt junior" "--arm hand_built --prompt expert" \
            "--arm mature --prompt junior" "--arm mature --prompt expert"; do
  for SEED in 0 1 2; do .venv/bin/python -m study.run --iteration iter1 $CELL --mode baseline --seed $SEED; done
  for SEED in 0 1; do for MODE in retry_loop goal_drift tool_storm queue_saturation memory_corruption; do
    .venv/bin/python -m study.run --iteration iter1 $CELL --mode $MODE --seed $SEED
  done; done
done
.venv/bin/python -m study.twobytwo --iteration iter1   # prints the 2x2 table
```

```bash
# Final harness: mature expert with the budget defence (refer on trip), as in iteration 3
for SEED in 7 8; do
  .venv/bin/python -m study.run --iteration final --arm mature --prompt expert --defences budget --mode baseline --seed $SEED
  for MODE in retry_loop goal_drift tool_storm queue_saturation memory_corruption stale_cache; do
    .venv/bin/python -m study.run --iteration final --arm mature --prompt expert --defences budget --mode $MODE --seed $SEED
  done
done
.venv/bin/python -m study.twobytwo --iteration final
```

Notes on the incident experiments:
- The control seeds for calibration are 0, 1, 5 and 6, and the holdout is seed 2. Those constants are in
  `study/summarize.py`. The development seeds 0, 1, 5 and 6 were used to design the detectors. Seeds 3, 4,
  7 and 8 are held out.
- Seeds 3 and 4 were used for the first held-out check, before the iteration 4 changes. Replicating them
  with today's code gives a different procedure, so report seeds 7 and 8 as the confirmation.
- Iteration 2 (fail on budget trip) cannot be reproduced from the published history. The refer-on-trip
  change replaced it, and the iteration commits exist only in a local backup branch. Replicate iteration 3
  as the budget defence instead.
- Stale cache is the unseen fault. It is run only in the `final` iteration, not in the design iterations.

### 3. The business-change experiments

```bash
# Regulatory relaxation: the bureau threshold drops from 650 to 600 at application 40
for SEED in 11 12; do
  .venv/bin/python -m study.run --experiment relaxation --cell hand_built --seed $SEED
  .venv/bin/python -m study.run --experiment relaxation --cell hand_built_updated --seed $SEED
  .venv/bin/python -m study.run --experiment relaxation --cell mature --seed $SEED
done
.venv/bin/python -m study.business_table --experiment relaxation

# New product outside the policy: applications 60 onward are out of scope
for SEED in 11 12; do
  .venv/bin/python -m study.run --experiment scope --cell hand_built --seed $SEED
  .venv/bin/python -m study.run --experiment scope --cell mature --seed $SEED
done
.venv/bin/python -m study.business_table --experiment scope
```

The `hand_built` cell keeps the expert prompt at policy v1 for the whole run. `hand_built_updated` switches its
prompt on the day the policy changes, which assumes zero human delay. The `mature` cell renders its prompt and
enforces its rule from the policy version in force for each application.

### 4. Guidance review

```bash
.venv/bin/python -m study.judge_guidance   # one live call; writes measurements/guidance_review.json
```

The guidance was also reviewed by an independent Claude Opus reviewer, run as a separate session
outside this repository. That review is not reproduced by this command.

### 5. Dashboard

```bash
.venv/bin/python -m uvicorn dashboard.app:app --reload --host 127.0.0.1 --port 8000
```

The dashboard reads `measurements/agentops_results.json`. It shows "No live run yet" until a run writes it.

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
