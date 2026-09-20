"""Schemas for the wire transfer fraud detection agent."""
from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field


class WireTransferInput(BaseModel):
    transaction_id: str
    originator_account: str
    beneficiary_account: str
    beneficiary_bank_country: str
    amount: float
    currency: str = "USD"
    purpose_code: str
    timestamp: str


class WireTransferOutput(BaseModel):
    transaction_id: str
    risk_score: float = Field(ge=0.0, le=1.0)
    fraud_signals: list[str]
    decision: Literal["approve", "decline", "review"]
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str


class AgentState(TypedDict):
    transaction_id: str
    originator_account: str
    beneficiary_account: str
    beneficiary_bank_country: str
    amount: float
    currency: str
    purpose_code: str
    timestamp: str
    risk_score: float | None
    fraud_signals: list[str]
    decision: str | None
    confidence: float | None
    reasoning: str | None
    errors: list[str]
