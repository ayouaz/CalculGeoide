from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates


def create_web_router() -> APIRouter:
    """Create the HTML web layer router."""
    router = APIRouter()
    templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent / "templates"))

    @router.get("/", response_class=HTMLResponse)
    def home(request: Request) -> HTMLResponse:
        """Render the web console."""
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "default_payload": {
                    "project_name": "Audit_LiDAR_Autoroute_Est_Ouest",
                    "output_dir": "outputs_web",
                    "database": "outputs_web/geoid_project.sqlite",
                    "method": "kriging",
                    "grid_step_m": 50.0,
                    "bbox_margin_m": 250.0,
                    "input_crs": "EPSG:4326",
                    "working_crs": "EPSG:4326",
                }
            },
        )

    return router
