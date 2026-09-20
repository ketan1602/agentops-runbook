"""FastAPI application for the AgentOps runbook dashboard."""
from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from dashboard.routes.demo import router as demo_router
from dashboard.routes.eval_routes import router as eval_router
from dashboard.routes.metrics import router as metrics_router
from dashboard.routes.overview import router as overview_router

app = FastAPI(title="AgentOps Runbook Dashboard", version="1.0.0")

app.include_router(overview_router)
app.include_router(demo_router)
app.include_router(metrics_router)
app.include_router(eval_router)

_static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=_static_dir), name="static")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "agentops-runbook-dashboard"}
