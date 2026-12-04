"""LangGraph for the lending agent: pull_bureau -> assess -> END."""

from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from agents.lending.context import RunContext
from agents.lending.nodes import assess_node, pull_bureau_node
from agents.lending.state import LendingState


def build_graph(ctx: RunContext):
    graph = StateGraph(LendingState)
    graph.add_node("pull_bureau", pull_bureau_node(ctx))
    graph.add_node("assess", assess_node(ctx))
    graph.add_edge(START, "pull_bureau")
    graph.add_edge("pull_bureau", "assess")
    graph.add_edge("assess", END)
    return graph.compile()
