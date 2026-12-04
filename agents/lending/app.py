"""Wraps the lending graph in agent-harness-core. No external stores: runs never read
POSTGRES_URL or REDIS_URL from the shell, so results do not depend on the local environment."""

from __future__ import annotations

from harness_core import AgentHarness, HarnessConfig, StoreBundle
from harness_core.stores.approval import NullApprovalStore
from harness_core.stores.checkpoint import NullCheckpointStore
from harness_core.stores.circuit_breaker import NullCircuitBreaker
from harness_core.stores.episodic import NullEpisodicStore
from harness_core.stores.event_bus import NullAuditEventBus
from harness_core.stores.knowledge_graph import NullKnowledgeGraph

from agents.lending.context import RunContext
from agents.lending.graph import build_graph
from agents.lending.schemas import LendingDecision, LoanApplication

AGENT_NAME = "msme-working-capital-lending"
AGENT_VERSION = "2.0.0"


def null_stores() -> StoreBundle:
    return StoreBundle(
        checkpoint=NullCheckpointStore(),
        circuit_breaker=NullCircuitBreaker(),
        episodic=NullEpisodicStore(),
        knowledge_graph=NullKnowledgeGraph(),
        approval=NullApprovalStore(),
        event_bus=NullAuditEventBus(),
    )


def build_harness(ctx: RunContext, config: HarnessConfig) -> AgentHarness:
    return AgentHarness(
        graph=build_graph(ctx),
        agent_name=AGENT_NAME,
        agent_version=AGENT_VERSION,
        input_schema=LoanApplication,
        output_schema=LendingDecision,
        config=config,
        stores=null_stores(),
    )
