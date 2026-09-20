"""Schemas for the card-not-present fraud detection agent."""
from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field


class CardNotPresentInput(BaseModel):
    transaction_id: str
    card_last4: str
    merchant_id: str
    amount: float
    currency: str = "USD"
    billing_zip: str
    shipping_zip: str
    ip_country: str
    device_fingerprint: str
    timestamp: str


class CardNotPresentOutput(BaseModel):
    transaction_id: str
    risk_score: float = Field(ge=0.0, le=1.0)
    fraud_signals: list[str]
    decision: Literal["approve", "decline", "review"]
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str


class AgentState(TypedDict):
    transaction_id: str
    card_last4: str
    merchant_id: str
    amount: float
    currency: str
    billing_zip: str
    shipping_zip: str
    ip_country: str
    device_fingerprint: str
    timestamp: str
    risk_score: float | None
    fraud_signals: list[str]
    decision: str | None
    confidence: float | None
    reasoning: str | None
    errors: list[str]
