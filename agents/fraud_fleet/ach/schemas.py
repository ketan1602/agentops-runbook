"""Schemas for the ACH fraud detection agent."""
from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field


class ACHInput(BaseModel):
    transaction_id: str
    originator_id: str
    receiver_id: str
    amount: float
    sec_code: Literal["PPD", "CCD", "WEB", "TEL"]
    entry_class: str
    timestamp: str


class ACHOutput(BaseModel):
    transaction_id: str
    risk_score: float = Field(ge=0.0, le=1.0)
    fraud_signals: list[str]
    decision: Literal["approve", "decline", "review"]
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str


class AgentState(TypedDict):
    transaction_id: str
    originator_id: str
    receiver_id: str
    amount: float
    sec_code: str
    entry_class: str
    timestamp: str
    risk_score: float | None
    fraud_signals: list[str]
    decision: str | None
    confidence: float | None
    reasoning: str | None
    errors: list[str]
