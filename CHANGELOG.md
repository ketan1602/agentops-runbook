# Changelog

## [Unreleased] - ENG-12 2x2 experiment

### Added
- 2x2 design: junior or expert prompt by hand-built or mature enforcement. Cells are named
  `hand_built_junior`, `hand_built_expert`, `mature_junior` and `mature_expert`.
- Mature arm: kernel loop with an eval gate (structure cap 2, consistency cap 3) and telemetry
  fields on each row.
- Regulator guideline layers under `guidelines/`, rendered into the mature arms only.
- `study.twobytwo` prints the 2x2 table from an iteration's summary.
- Eval SLOs `eval_failure_rate` and `exhausted_rate`, calibrated per cell.

## [2.0.0] - 2026-12-04 (ENG-12)

### Changed
- Rebuilt as an MSME working-capital lending agent (approve, decline or refer) on LangGraph, wrapped
  in agent-harness-core v3.1.1.
- Every failure mode is injected into the live model call path. No mock results.
- Model client is OpenAI-compatible (`LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`), matching the
  cognitive-load-audit project. Requires `.env`; there is no fallback.
- Scoring is deterministic against a planted decision from a seeded generator.
- Dashboard reads `measurements/agentops_results.json`. It shows "No live run yet" until a run
  writes it.

### Removed
- v1.0.0 fraud fleet, its model client and its dependencies, simulated chaos results and demo routes.

### Note on v1.0.0
The v1.0.0 build's reported results were hard-coded and not produced by a live run. Those numbers
are withdrawn.

## [1.0.0] - 2026-09-20

- Fraud fleet of five agents, simulated chaos scenarios, SLO monitor, runbooks and a dashboard.
