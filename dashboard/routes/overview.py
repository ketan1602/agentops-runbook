"""Overview route: serves the landing page."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import FileResponse

from common.paths import REPO_ROOT

router = APIRouter()


@router.get("/")
async def overview_page() -> FileResponse:
    return FileResponse(REPO_ROOT / "dashboard" / "static" / "index.html")
