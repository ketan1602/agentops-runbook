# AgentOps Role Definition

## What AgentOps Is

AgentOps is the operational discipline for AI agent systems. It sits between:
- **SRE** — owns infrastructure uptime, infrastructure SLOs, and platform reliability.
- **Agent Authors** — own business logic, prompts, and agent behaviour.

AgentOps owns everything in between: how agents behave at runtime under production load.

## Core Responsibilities

**SLO Ownership**
Define, maintain, and alert on agent-specific SLOs:
`intent_fidelity`, `goal_completion_rate`, `escalation_rate`.

**Runbook Ownership**
Write and maintain a runbook for every known failure mode.
Each runbook covers detection, root cause, immediate response, and prevention.

**Chaos Engineering**
Maintain the chaos injection suite. Run controlled experiments to validate
that SLOs detect failures before standard monitoring.

**Fleet Observability**
Own the agent metrics dashboard. Ensure every agent emits:
- `retry_attempts` histogram
- `token_usage` summary
- `lifecycle_states` trace
- `cost_usd` per run

## What AgentOps Is Not

- Not SRE: AgentOps does not own Kubernetes, networking, or infrastructure SLOs.
- Not an Agent Author: AgentOps does not write prompts or business logic.
- Not a testing team: AgentOps validates production behaviour, not unit test coverage.

## Escalation Path

AgentOps page → Agent Author (goal drift, schema issues) → SRE (infrastructure limits).
