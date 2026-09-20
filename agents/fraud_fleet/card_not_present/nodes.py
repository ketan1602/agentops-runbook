"""LangGraph nodes for the card-not-present fraud detection agent."""
from __future__ import annotations

import json

from agents.fraud_fleet._llm import complete
from agents.fraud_fleet.card_not_present.schemas import AgentState

_SYSTEM = (
    "You are a fraud detection specialist for card-not-present (CNP/ecommerce) transactions. "
    "Analyse the transaction and return a JSON object with keys: "
    "risk_score (0.0-1.0), fraud_signals (list of strings), "
    "decision (approve|decline|review), confidence (0.0-1.0), reasoning (string)."
)


async def analyse_node(state: AgentState) -> dict:
    """Analyse a card-not-present transaction for fraud signals."""
    zip_match = "match" if state["billing_zip"] == state["shipping_zip"] else "mismatch"
    prompt = (
        f"Transaction {state['transaction_id']}: "
        f"card ending {state['card_last4']}, merchant {state['merchant_id']}, "
        f"amount {state['amount']} {state['currency']}, "
        f"billing/shipping zip {zip_match}, IP country: {state['ip_country']}, "
        f"device: {state['device_fingerprint'][:12]}..., timestamp: {state['timestamp']}. "
        "Respond with JSON only."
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
