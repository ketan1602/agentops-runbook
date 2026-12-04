"""Metrics routes: the metrics page and the live results file it renders."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import FileResponse, JSONResponse

from common.paths import REPO_ROOT
from study.results import load

router = APIRouter()


@router.get("/metrics")
async def metrics_page() -> FileResponse:
    return FileResponse(REPO_ROOT / "dashboard" / "static" / "metrics.html")


@router.get("/api/metrics/data")
async def metrics_data() -> JSONResponse:
    return JSONResponse(load())
