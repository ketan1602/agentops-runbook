"""AgentHarness factory for the ACH fraud detection agent."""
from __future__ import annotations

from harness_core import AgentHarness, load_config
from langgraph.graph import StateGraph

from agents.fraud_fleet.ach.nodes import analyse_node
from agents.fraud_fleet.ach.schemas import ACHInput, ACHOutput, AgentState


def build_harness(config_path: str = "config/harness.yaml") -> AgentHarness:
    """Return a fully configured AgentHarness for ACH fraud detection."""
    graph = StateGraph(AgentState)
    graph.add_node("analyse", analyse_node)
    graph.set_entry_point("analyse")
    graph.set_finish_point("analyse")
    return AgentHarness(
        graph=graph.compile(),
        agent_name="ach-fraud",
        agent_version="1.0.0",
        input_schema=ACHInput,
        output_schema=ACHOutput,
        config=load_config(config_path),
    )
