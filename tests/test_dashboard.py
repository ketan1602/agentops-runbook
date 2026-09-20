"""Tests for the FastAPI dashboard routes."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from dashboard.app import app


@pytest.fixture
def client():
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


async def test_overview_returns_200(client):
    async with client as c:
        resp = await c.get("/")
    assert resp.status_code == 200


async def test_demo_page_returns_200(client):
    async with client as c:
        resp = await c.get("/demo")
    assert resp.status_code == 200


async def test_metrics_page_returns_200(client):
    async with client as c:
        resp = await c.get("/metrics")
    assert resp.status_code == 200


async def test_eval_page_returns_200(client):
    async with client as c:
        resp = await c.get("/eval")
    assert resp.status_code == 200


async def test_demo_run_retry_loop_returns_violations(client):
    async with client as c:
        resp = await c.post("/api/demo/run", data={"failure_mode": "retry_loop"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["failure_mode"] == "retry_loop"
    assert data["agentops_slos"]["slo_ok"] is False
    assert len(data["agentops_slos"]["violations"]) > 0


async def test_demo_run_unknown_mode_returns_400(client):
    async with client as c:
        resp = await c.post("/api/demo/run", data={"failure_mode": "nonexistent"})
    assert resp.status_code == 400
    assert "error" in resp.json()


async def test_metrics_data_returns_200(client):
    async with client as c:
        resp = await c.get("/api/metrics/data")
    assert resp.status_code == 200
    data = resp.json()
    assert "failure_modes_tested" in data
    assert "charts" in data


async def test_eval_data_returns_200(client):
    async with client as c:
        resp = await c.get("/api/eval/data")
    assert resp.status_code == 200
    data = resp.json()
    assert "intent_fidelity" in data
    assert "goal_completion_rate" in data
