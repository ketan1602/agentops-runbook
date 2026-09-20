"""LangGraph nodes for the card-present fraud detection agent."""
from __future__ import annotations

import json

from agents.fraud_fleet._llm import complete
from agents.fraud_fleet.card_present.schemas import AgentState

_SYSTEM = (
    "You are a fraud detection specialist for card-present (POS) transactions. "
    "Analyse the transaction and return a JSON object with keys: "
    "risk_score (0.0-1.0), fraud_signals (list of strings), "
    "decision (approve|decline|review), confidence (0.0-1.0), reasoning (string)."
)


async def analyse_node(state: AgentState) -> dict:
    """Analyse a card-present transaction for fraud signals."""
    prompt = (
        f"Transaction {state['transaction_id']}: "
        f"card ending {state['card_last4']}, merchant {state['merchant_id']} "
        f"({state['merchant_category']}), amount {state['amount']} {state['currency']}, "
        f"POS mode: {state['pos_entry_mode']}, terminal: {state['terminal_id']}, "
        f"timestamp: {state['timestamp']}. Respond with JSON only."
    )
    raw = await complete(_SYSTEM, prompt)
    data = json.loads(raw.strip())
    return {
        "transaction_id": state["transaction_id"],
        "risk_score": float(data["risk_score"]),
        "fraud_signals": data.get("fraud_signals", []),
        "decision": data["decision"],
        "confidence": float(data["confidence"]),
        "reasoning": data["reasoning"],
        "errors": state.get("errors", []),
    }
