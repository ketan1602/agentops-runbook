"""Overview route — serves the dashboard index page."""
from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter()


@router.get("/")
async def overview_page() -> FileResponse:
    return FileResponse("dashboard/static/index.html")
