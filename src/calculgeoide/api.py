from __future__ import annotations

from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field
from starlette.staticfiles import StaticFiles

from .exceptions import CalculGeoideError
from .models import ProjectMetadata
from .service import GeodeticWorkflowService, WorkflowArtifacts, WorkflowRequest
from .uploads import UploadedFileValidator
from .web import create_web_router


class WorkflowPayload(BaseModel):
    """REST payload for a workflow execution."""

    project_name: str = "Audit_LiDAR_Autoroute_Est_Ouest"
    output_dir: str = "outputs_api"
    database: str = "outputs_api/geoid_project.sqlite"
    method: Literal["kriging", "lsc"] = "kriging"
    grid_step_m: float = Field(default=50.0, gt=0.0)
    bbox_margin_m: float = Field(default=250.0, ge=0.0)
    input_crs: str = "EPSG:4326"
    working_crs: str = "EPSG:4326"
    show_plot: bool = False


class GcpPayload(BaseModel):
    """REST payload for a single GCP."""

    name: str
    x: float
    y: float
    h_gnss: float
    h_niv: float
    n_grav: float
    sigma: float = 0.02


class TrajectoryPayload(BaseModel):
    """REST payload for a single trajectory vertex."""

    station: float
    x: float
    y: float


class WorkflowFromDataPayload(WorkflowPayload):
    """REST payload for user-provided terrain data."""

    gcps: list[GcpPayload]
    trajectory: list[TrajectoryPayload]


def create_api_app() -> FastAPI:
    """Create the FastAPI application."""
    app = FastAPI(
        title="CalculGeoide API",
        version="1.0.0",
        description="API REST pour la gestion de projet geodesique et le calcul de geoide hybride.",
    )

    static_directory = Path(__file__).resolve().parent / "static"
    app.mount("/static", StaticFiles(directory=str(static_directory)), name="static")
    app.include_router(create_web_router(), tags=["web"])

    @app.get("/api/v1/health", tags=["api"])
    def health() -> dict[str, str]:
        """Return a simple health response."""
        return {"status": "ok"}

    @app.post("/api/v1/workflows/mock", tags=["api"])
    def run_mock_workflow(payload: WorkflowPayload) -> dict[str, object]:
        """Run the workflow on generated mock data."""
        try:
            service, request = _build_service_and_request(payload)
            artifacts = service.run(request)
        except CalculGeoideError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _serialize_artifacts(artifacts)

    @app.post("/api/v1/workflows/from-data", tags=["api"])
    def run_workflow_from_data(payload: WorkflowFromDataPayload) -> dict[str, object]:
        """Run the workflow on caller-provided terrain data."""
        try:
            service, request = _build_service_and_request(payload)
            gcps = pd.DataFrame([item.model_dump() for item in payload.gcps])
            trajectory = pd.DataFrame([item.model_dump() for item in payload.trajectory])
            gcps, trajectory = service.validate_input_dataframes(gcps=gcps, trajectory=trajectory)
            artifacts = service.run_from_dataframes(
                request=request,
                gcps=gcps,
                trajectory=trajectory,
            )
        except CalculGeoideError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return _serialize_artifacts(artifacts)

    @app.post("/api/v1/workflows/from-files", tags=["api"])
    async def run_workflow_from_files(
        project_name: str = Form(default="Projet Terrain"),
        output_dir: str = Form(default="outputs_upload"),
        database: str = Form(default="outputs_upload/geoid_project.sqlite"),
        method: Literal["kriging", "lsc"] = Form(default="kriging"),
        grid_step_m: float = Form(default=50.0),
        bbox_margin_m: float = Form(default=250.0),
        input_crs: str = Form(default="EPSG:4326"),
        working_crs: str = Form(default="EPSG:4326"),
        show_plot: bool = Form(default=False),
        gcps_file: UploadFile = File(...),
        trajectory_file: UploadFile = File(...),
    ) -> dict[str, object]:
        """Run the workflow from uploaded CSV/TXT files."""
        payload = WorkflowPayload(
            project_name=project_name,
            output_dir=output_dir,
            database=database,
            method=method,
            grid_step_m=grid_step_m,
            bbox_margin_m=bbox_margin_m,
            input_crs=input_crs,
            working_crs=working_crs,
            show_plot=show_plot,
        )
        try:
            service, request = _build_service_and_request(payload)
            validator = UploadedFileValidator(service.project_manager)
            bundle = validator.from_bytes(
                gcps_content=await gcps_file.read(),
                trajectory_content=await trajectory_file.read(),
            )
            artifacts = service.run_from_dataframes(
                request=request,
                gcps=bundle.gcps,
                trajectory=bundle.trajectory,
            )
            response = _serialize_artifacts(artifacts)
            response["upload_summary"] = bundle.summary()
            return response
        except CalculGeoideError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return app


def _build_service_and_request(
    payload: WorkflowPayload,
) -> tuple[GeodeticWorkflowService, WorkflowRequest]:
    """Build a workflow service and request from a REST payload."""
    metadata = ProjectMetadata(
        project_name=payload.project_name,
        database_path=Path(payload.database),
        crs=payload.working_crs,
        input_crs=payload.input_crs,
        coordinate_unit="degrees",
        description="Projet geodesique pilote via l'API REST.",
    )
    service = GeodeticWorkflowService(metadata=metadata)
    request = WorkflowRequest(
        project_name=payload.project_name,
        output_dir=Path(payload.output_dir),
        database_path=Path(payload.database),
        method=payload.method,
        grid_step_m=payload.grid_step_m,
        bbox_margin_m=payload.bbox_margin_m,
        input_crs=payload.input_crs,
        working_crs=payload.working_crs,
        show_plot=payload.show_plot,
    )
    return service, request


def _serialize_artifacts(artifacts: WorkflowArtifacts) -> dict[str, object]:
    """Serialize workflow artifacts for JSON responses."""
    artifact_dict = artifacts.as_dict()
    return {
        key: str(value) if isinstance(value, Path) else value
        for key, value in artifact_dict.items()
    }


app = create_api_app()
