"""AgentHarness factory for the multi-channel aggregator fraud detection agent."""
from __future__ import annotations

from harness_core import AgentHarness, load_config
from langgraph.graph import StateGraph

from agents.fraud_fleet.aggregator.nodes import analyse_node
from agents.fraud_fleet.aggregator.schemas import AgentState, AggregatorInput, AggregatorOutput


def build_harness(config_path: str = "config/harness.yaml") -> AgentHarness:
    """Return a fully configured AgentHarness for multi-channel fraud aggregation."""
    graph = StateGraph(AgentState)
    graph.add_node("analyse", analyse_node)
    graph.set_entry_point("analyse")
    graph.set_finish_point("analyse")
    return AgentHarness(
        graph=graph.compile(),
        agent_name="aggregator-fraud",
        agent_version="1.0.0",
        input_schema=AggregatorInput,
        output_schema=AggregatorOutput,
        config=load_config(config_path),
    )
