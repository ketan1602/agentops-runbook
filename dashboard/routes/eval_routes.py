"""Eval route — fleet SLO baseline evaluation data."""
from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import FileResponse, JSONResponse

router = APIRouter()

_FLEET_BASELINE = {
    "intent_fidelity": 0.97,
    "goal_completion_rate": 0.99,
    "escalation_rate": 0.08,
    "thresholds": {
        "intent_fidelity": 0.95,
        "goal_completion_rate": 0.98,
        "escalation_rate": 0.15,
    },
    "status": "healthy",
    "description": "Fraud fleet SLO baseline — all channels combined",
}


@router.get("/eval")
async def eval_page() -> FileResponse:
    return FileResponse("dashboard/static/eval.html")


@router.get("/api/eval/data")
async def eval_data() -> JSONResponse:
    return JSONResponse(_FLEET_BASELINE)
