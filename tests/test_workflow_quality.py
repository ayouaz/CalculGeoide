from __future__ import annotations

from pathlib import Path

from calculgeoide.models import ProjectMetadata
from calculgeoide.service import GeodeticWorkflowService, WorkflowRequest


def test_workflow_supports_projected_input_and_quality_report(tmp_path: Path) -> None:
    output_dir = tmp_path / "outputs"
    database_path = output_dir / "geoid_project.sqlite"
    metadata = ProjectMetadata(
        project_name="Test Project",
        database_path=database_path,
        crs="EPSG:4326",
        input_crs="EPSG:32631",
        coordinate_unit="degrees",
        description="Test workflow with projected input.",
    )
    service = GeodeticWorkflowService(metadata=metadata)
    request = WorkflowRequest(
        project_name="Test Project",
        output_dir=output_dir,
        database_path=database_path,
        method="kriging",
        grid_step_m=100.0,
        bbox_margin_m=300.0,
        input_crs="EPSG:32631",
        working_crs="EPSG:4326",
    )

    artifacts = service.run(request)

    assert artifacts.database.exists()
    assert artifacts.ascii_gcps.exists()
    assert artifacts.gtx_grid.exists()
    assert artifacts.validation_figure.exists()
    assert artifacts.quality_report.metrics.gcp_count == 11
    assert artifacts.quality_report.metrics.leave_one_out_rmse_m >= 0.0
    assert artifacts.grid.definition.coordinate_unit == "degrees"
