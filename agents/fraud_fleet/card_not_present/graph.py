"""AgentHarness factory for the card-not-present fraud detection agent."""
from __future__ import annotations

from harness_core import AgentHarness, load_config
from langgraph.graph import StateGraph

from agents.fraud_fleet.card_not_present.nodes import analyse_node
from agents.fraud_fleet.card_not_present.schemas import (
    AgentState,
    CardNotPresentInput,
    CardNotPresentOutput,
)


def build_harness(config_path: str = "config/harness.yaml") -> AgentHarness:
    """Return a fully configured AgentHarness for card-not-present fraud detection."""
    graph = StateGraph(AgentState)
    graph.add_node("analyse", analyse_node)
    graph.set_entry_point("analyse")
    graph.set_finish_point("analyse")
    return AgentHarness(
        graph=graph.compile(),
        agent_name="card-not-present-fraud",
        agent_version="1.0.0",
        input_schema=CardNotPresentInput,
        output_schema=CardNotPresentOutput,
        config=load_config(config_path),
    )
