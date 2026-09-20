"""Tests for fraud fleet agent harnesses — all 5 agents with patched LLM."""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

_LLM_JSON = json.dumps({
    "risk_score": 0.1,
    "fraud_signals": [],
    "decision": "approve",
    "confidence": 0.95,
    "reasoning": "Low risk",
})

_AGG_JSON = json.dumps({
    "cross_channel_risk": 0.05,
    "pattern": "isolated",
    "block_recommended": False,
    "alert_level": "info",
    "synthesis": "No coordinated fraud detected",
})

_PATCH = "agents.fraud_fleet._llm.complete"


@patch(_PATCH, new_callable=AsyncMock, return_value=_LLM_JSON)
async def test_card_present_harness(_mock):
    from agents.fraud_fleet.card_present.graph import build_harness
    result = await build_harness().run({
        "transaction_id": "TXN-CP-001", "card_last4": "1234",
        "merchant_id": "M001", "amount": 99.99, "currency": "USD",
        "merchant_category": "retail", "pos_entry_mode": "chip",
        "terminal_id": "T001", "timestamp": "2026-01-01T12:00:00Z",
    })
    assert result.success


@patch(_PATCH, new_callable=AsyncMock, return_value=_LLM_JSON)
async def test_card_not_present_harness(_mock):
    from agents.fraud_fleet.card_not_present.graph import build_harness
    result = await build_harness().run({
        "transaction_id": "TXN-CNP-001", "card_last4": "5678",
        "merchant_id": "M002", "amount": 250.0, "currency": "USD",
        "billing_zip": "10001", "shipping_zip": "10001",
        "ip_country": "US", "device_fingerprint": "abc123xyz456",
        "timestamp": "2026-01-01T12:00:00Z",
    })
    assert result.success


@patch(_PATCH, new_callable=AsyncMock, return_value=_LLM_JSON)
async def test_wire_transfer_harness(_mock):
    from agents.fraud_fleet.wire_transfer.graph import build_harness
    result = await build_harness().run({
        "transaction_id": "TXN-WT-001", "originator_account": "ACC-001",
        "beneficiary_account": "ACC-002", "beneficiary_bank_country": "US",
        "amount": 5000.0, "currency": "USD", "purpose_code": "TRADE",
        "timestamp": "2026-01-01T12:00:00Z",
    })
    assert result.success


@patch(_PATCH, new_callable=AsyncMock, return_value=_LLM_JSON)
async def test_ach_harness(_mock):
    from agents.fraud_fleet.ach.graph import build_harness
    result = await build_harness().run({
        "transaction_id": "TXN-ACH-001", "originator_id": "ORG-001",
        "receiver_id": "REC-001", "amount": 1200.0, "sec_code": "PPD",
        "entry_class": "payroll", "timestamp": "2026-01-01T12:00:00Z",
    })
    assert result.success


@patch(_PATCH, new_callable=AsyncMock, return_value=_AGG_JSON)
async def test_aggregator_harness(_mock):
    from agents.fraud_fleet.aggregator.graph import build_harness
    result = await build_harness().run({
        "customer_id": "CUST-001", "time_window_minutes": 60,
        "card_present_signals": [], "card_not_present_signals": [],
        "wire_signals": [], "ach_signals": [],
    })
    assert result.success
    d = result.output.model_dump() if hasattr(result.output, "model_dump") else result.output
    assert "cross_channel_risk" in d
    assert d["pattern"] in {"isolated", "coordinated", "escalating"}
