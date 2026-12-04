"""FastAPI app for the AgentOps runbook dashboard: overview, metrics from the live results file."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from common.paths import REPO_ROOT
from dashboard.routes.metrics import router as metrics_router
from dashboard.routes.overview import router as overview_router

app = FastAPI(title="AgentOps Runbook Dashboard", version="2.0.0")

app.include_router(overview_router)
app.include_router(metrics_router)
app.mount("/static", StaticFiles(directory=REPO_ROOT / "dashboard" / "static"), name="static")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "agentops-runbook-dashboard"}
