"""LangGraph nodes for the wire transfer fraud detection agent."""
from __future__ import annotations

import json

from agents.fraud_fleet._llm import complete
from agents.fraud_fleet.wire_transfer.schemas import AgentState

_SYSTEM = (
    "You are a fraud detection specialist for wire transfer transactions. "
    "Assess cross-border and high-value transfer risk. "
    "Return a JSON object with keys: "
    "risk_score (0.0-1.0), fraud_signals (list of strings), "
    "decision (approve|decline|review), confidence (0.0-1.0), reasoning (string)."
)


async def analyse_node(state: AgentState) -> dict:
    """Analyse a wire transfer for fraud signals."""
    prompt = (
        f"Transaction {state['transaction_id']}: "
        f"originator {state['originator_account'][:8]}... to beneficiary "
        f"{state['beneficiary_account'][:8]}... in {state['beneficiary_bank_country']}, "
        f"amount {state['amount']} {state['currency']}, "
        f"purpose: {state['purpose_code']}, timestamp: {state['timestamp']}. "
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
