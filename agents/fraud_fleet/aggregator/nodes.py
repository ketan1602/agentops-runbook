"""LangGraph nodes for the multi-channel aggregator fraud detection agent."""
from __future__ import annotations

import json

from agents.fraud_fleet._llm import complete
from agents.fraud_fleet.aggregator.schemas import AgentState

_SYSTEM = (
    "You are a senior fraud analyst synthesising signals across all payment channels "
    "for a single customer. Look for coordinated fraud patterns spanning card-present, "
    "card-not-present, wire, and ACH channels within the time window. "
    "Return a JSON object with keys: "
    "cross_channel_risk (0.0-1.0), pattern (isolated|coordinated|escalating), "
    "block_recommended (bool), alert_level (info|warning|critical), synthesis (string)."
)


async def analyse_node(state: AgentState) -> dict:
    """Synthesise multi-channel signals for cross-channel fraud detection."""
    total_signals = (
        len(state["card_present_signals"])
        + len(state["card_not_present_signals"])
        + len(state["wire_signals"])
        + len(state["ach_signals"])
    )
    prompt = (
        f"Customer {state['customer_id']} — {state['time_window_minutes']}min window, "
        f"{total_signals} total signals: "
        f"{len(state['card_present_signals'])} card-present, "
        f"{len(state['card_not_present_signals'])} CNP, "
        f"{len(state['wire_signals'])} wire, "
        f"{len(state['ach_signals'])} ACH. "
        "Assess cross-channel coordination. Respond with JSON only."
    )
    raw = await complete(_SYSTEM, prompt)
    data = json.loads(raw.strip())
    return {
        "customer_id": state["customer_id"],
        "cross_channel_risk": float(data["cross_channel_risk"]),
        "pattern": data["pattern"],
        "block_recommended": bool(data["block_recommended"]),
        "alert_level": data["alert_level"],
        "synthesis": data["synthesis"],
        "errors": state.get("errors", []),
    }
