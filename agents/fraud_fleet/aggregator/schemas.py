"""Schemas for the multi-channel aggregator fraud detection agent."""
from __future__ import annotations

from typing import Literal, TypedDict

from pydantic import BaseModel, Field


class AggregatorInput(BaseModel):
    customer_id: str
    time_window_minutes: int
    card_present_signals: list[dict] = Field(default_factory=list)
    card_not_present_signals: list[dict] = Field(default_factory=list)
    wire_signals: list[dict] = Field(default_factory=list)
    ach_signals: list[dict] = Field(default_factory=list)


class AggregatorOutput(BaseModel):
    customer_id: str
    cross_channel_risk: float = Field(ge=0.0, le=1.0)
    pattern: Literal["isolated", "coordinated", "escalating"]
    block_recommended: bool
    alert_level: Literal["info", "warning", "critical"]
    synthesis: str


class AgentState(TypedDict):
    customer_id: str
    time_window_minutes: int
    card_present_signals: list[dict]
    card_not_present_signals: list[dict]
    wire_signals: list[dict]
    ach_signals: list[dict]
    cross_channel_risk: float | None
    pattern: str | None
    block_recommended: bool | None
    alert_level: str | None
    synthesis: str | None
    errors: list[str]
