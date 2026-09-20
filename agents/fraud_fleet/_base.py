"""Shared TypedDict state base for all fraud fleet agents."""
from __future__ import annotations

from typing import TypedDict


class FraudAgentStateBase(TypedDict):
    """Common fields shared by all fraud detection agent states."""
    transaction_id: str
    risk_score: float | None
    fraud_signals: list[str]
    decision: str | None
    confidence: float | None
    reasoning: str | None
    errors: list[str]
