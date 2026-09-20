"""AgentHarness factory for the card-present fraud detection agent."""
from __future__ import annotations

from harness_core import AgentHarness, load_config
from langgraph.graph import StateGraph

from agents.fraud_fleet.card_present.nodes import analyse_node
from agents.fraud_fleet.card_present.schemas import AgentState, CardPresentInput, CardPresentOutput


def build_harness(config_path: str = "config/harness.yaml") -> AgentHarness:
    """Return a fully configured AgentHarness for card-present fraud detection."""
    graph = StateGraph(AgentState)
    graph.add_node("analyse", analyse_node)
    graph.set_entry_point("analyse")
    graph.set_finish_point("analyse")
    return AgentHarness(
        graph=graph.compile(),
        agent_name="card-present-fraud",
        agent_version="1.0.0",
        input_schema=CardPresentInput,
        output_schema=CardPresentOutput,
        config=load_config(config_path),
    )
