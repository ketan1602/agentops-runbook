"""Schemas for the card-present fraud detection agent."""
from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field


class CardPresentInput(BaseModel):
    transaction_id: str
    card_last4: str
    merchant_id: str
    amount: float
    currency: str = "USD"
    merchant_category: str
    pos_entry_mode: Literal["chip", "swipe", "contactless", "manual"]
    terminal_id: str
    timestamp: str


class CardPresentOutput(BaseModel):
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
    merchant_category: str
    pos_entry_mode: str
    terminal_id: str
    timestamp: str
    risk_score: float | None
    fraud_signals: list[str]
    decision: str | None
    confidence: float | None
    reasoning: str | None
    errors: list[str]
