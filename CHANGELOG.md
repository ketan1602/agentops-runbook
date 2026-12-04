# Changelog

## [2.0.0] - 2026-12-04 (ENG-12)

### Changed
- Rebuilt as an MSME working-capital lending agent (approve, decline or refer) on LangGraph, wrapped
  in agent-harness-core v2.0.0.
- Every failure mode is injected into the live model call path. No mock results.
- Model client is OpenAI-compatible (`LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL`), matching the
  cognitive-load-audit project. Requires `.env`; there is no fallback.
- Scoring is deterministic against a planted decision from a seeded generator.
- Dashboard reads `measurements/agentops_results.json`. It shows "No live run yet" until a run
  writes it.

### Removed
- v1.0.0 fraud fleet, AI Refinery client (`airefinery-sdk`), `langchain-anthropic` and `anthropic`
  dependencies, simulated chaos results and demo routes.

### Note on v1.0.0
The v1.0.0 build called AI Refinery through `airefinery-sdk`. Its reported results were hard-coded
in `measurements/agentops_results.json` and were not produced by a live run. Those numbers are
withdrawn.

## [1.0.0] - 2026-09-20

- Fraud fleet of five agents, simulated chaos scenarios, SLO monitor, runbooks and a dashboard.
