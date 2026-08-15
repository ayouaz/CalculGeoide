from __future__ import annotations

from fastapi.testclient import TestClient

from calculgeoide.api import app


def test_api_health_endpoint() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_api_mock_workflow_endpoint(tmp_path) -> None:
    client = TestClient(app)
    payload = {
        "project_name": "API Test",
        "output_dir": str(tmp_path / "outputs_api"),
        "database": str(tmp_path / "outputs_api" / "geoid_project.sqlite"),
        "method": "lsc",
        "grid_step_m": 100.0,
        "bbox_margin_m": 300.0,
        "input_crs": "EPSG:32631",
        "working_crs": "EPSG:4326",
        "show_plot": False,
    }

    response = client.post("/api/v1/workflows/mock", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert "quality_report" in data
    assert data["quality_report"]["metrics"]["gcp_count"] == 11
