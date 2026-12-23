"""Test page for trying the API from a browser. Not mounted in production."""

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

PAGE = Path(__file__).resolve().parents[2] / "web" / "index.html"

router = APIRouter(include_in_schema=False)


@router.get("/")
def index() -> FileResponse:
    return FileResponse(PAGE, headers={"Cache-Control": "no-cache"})
