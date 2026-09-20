# Changelog

## [1.0.0] - 2026-09-20

### Added
- Fraud fleet of 5 agents: card_present, card_not_present, wire_transfer, ach, aggregator
- 5 chaos injection simulators (retry_loop, goal_drift, tool_storm, queue_saturation, memory_corruption)
- SLOMonitor with Strategy pattern dispatch: intent_fidelity, goal_completion_rate, escalation_rate
- 5 runbooks (one per failure mode)
- Dashboard with detection gap demo: standard monitoring vs AgentOps SLOs
- Measurements: 5/5 failure modes detected by SLOs, 0/5 by standard monitoring
