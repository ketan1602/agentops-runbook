"""AgentHarness factory for the wire transfer fraud detection agent."""
from __future__ import annotations

from harness_core import AgentHarness, load_config
from langgraph.graph import StateGraph

from agents.fraud_fleet.wire_transfer.nodes import analyse_node
from agents.fraud_fleet.wire_transfer.schemas import (
    AgentState,
    WireTransferInput,
    WireTransferOutput,
)


def build_harness(config_path: str = "config/harness.yaml") -> AgentHarness:
    """Return a fully configured AgentHarness for wire transfer fraud detection."""
    graph = StateGraph(AgentState)
    graph.add_node("analyse", analyse_node)
    graph.set_entry_point("analyse")
    graph.set_finish_point("analyse")
    return AgentHarness(
        graph=graph.compile(),
        agent_name="wire-transfer-fraud",
        agent_version="1.0.0",
        input_schema=WireTransferInput,
        output_schema=WireTransferOutput,
        config=load_config(config_path),
    )
