"""Demo route — interactive failure mode simulation with SLO comparison."""
from __future__ import annotations

from fastapi import APIRouter, Form
from fastapi.responses import FileResponse, JSONResponse

from chaos import _SIMULATORS
from slos.monitor import SLOMonitor

router = APIRouter()

_STANDARD_MONITORING = {
    "cpu_pct": 12,
    "memory_pct": 48,
    "http_error_rate_pct": 0,
    "p99_latency_ms": 145,
    "status": "all_green",
}


@router.get("/demo")
async def demo_page() -> FileResponse:
    return FileResponse("dashboard/static/demo.html")


@router.post("/api/demo/run")
async def demo_run(failure_mode: str = Form(...)) -> JSONResponse:
    simulator = _SIMULATORS.get(failure_mode)
    if not simulator:
        return JSONResponse(
            {"error": f"Unknown failure mode: {failure_mode}"},
            status_code=400,
        )
    results = simulator()
    slo_eval = SLOMonitor().evaluate(results)
    return JSONResponse({
        "failure_mode": failure_mode,
        "runs": len(results),
        "standard_monitoring": _STANDARD_MONITORING,
        "agentops_slos": slo_eval,
    })
