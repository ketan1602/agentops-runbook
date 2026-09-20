"""Metrics route — detection gap charts and measurement data."""
from __future__ import annotations

import json
import os

from fastapi import APIRouter
from fastapi.responses import FileResponse, JSONResponse

from dashboard.charts import detection_gap_chart, fleet_slo_chart, mttr_chart

router = APIRouter()

_RESULTS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "measurements", "agentops_results.json",
)


def _load_results() -> dict:
    with open(_RESULTS_PATH) as f:
        return json.load(f)


@router.get("/metrics")
async def metrics_page() -> FileResponse:
    return FileResponse("dashboard/static/metrics.html")


@router.get("/api/metrics/data")
async def metrics_data() -> JSONResponse:
    data = _load_results()
    return JSONResponse({
        **data,
        "charts": {
            "detection_gap": detection_gap_chart(),
            "mttr": mttr_chart(),
            "fleet_slo": fleet_slo_chart(),
        },
    })
