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


def test_api_upload_csv_endpoint(tmp_path) -> None:
    client = TestClient(app)
    gcps_csv = "\n".join(
        [
            "name,x,y,h_gnss,h_niv,n_grav,sigma",
            "GCP_01,405000.0,3985000.0,167.42,134.81,32.55,0.02",
            "GCP_02,406000.0,3985100.0,168.10,135.42,32.61,0.02",
            "GCP_03,407000.0,3985200.0,168.87,136.18,32.67,0.02",
        ]
    )
    trajectory_csv = "\n".join(
        [
            "station,x,y",
            "0,405000.0,3985000.0",
            "500,406000.0,3985100.0",
            "1000,407000.0,3985200.0",
        ]
    )
    response = client.post(
        "/api/v1/workflows/from-files",
        data={
            "project_name": "Upload Test",
            "output_dir": str(tmp_path / "outputs_upload"),
            "database": str(tmp_path / "outputs_upload" / "geoid_project.sqlite"),
            "method": "lsc",
            "grid_step_m": "100",
            "bbox_margin_m": "300",
            "input_crs": "EPSG:32631",
            "working_crs": "EPSG:4326",
        },
        files={
            "gcps_file": ("gcps.csv", gcps_csv, "text/csv"),
            "trajectory_file": ("trajectory.csv", trajectory_csv, "text/csv"),
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["upload_summary"]["gcp_rows"] == 3
    assert data["upload_summary"]["trajectory_rows"] == 3
    assert "quality_report" in data


def test_api_upload_rejects_invalid_trajectory_schema(tmp_path) -> None:
    client = TestClient(app)
    gcps_csv = "\n".join(
        [
            "name,x,y,h_gnss,h_niv,n_grav,sigma",
            "GCP_01,405000.0,3985000.0,167.42,134.81,32.55,0.02",
            "GCP_02,406000.0,3985100.0,168.10,135.42,32.61,0.02",
            "GCP_03,407000.0,3985200.0,168.87,136.18,32.67,0.02",
        ]
    )
    invalid_trajectory_csv = "\n".join(
        [
            "x,y",
            "405000.0,3985000.0",
            "406000.0,3985100.0",
        ]
    )
    response = client.post(
        "/api/v1/workflows/from-files",
        data={
            "project_name": "Upload Invalid",
            "output_dir": str(tmp_path / "outputs_invalid"),
            "database": str(tmp_path / "outputs_invalid" / "geoid_project.sqlite"),
            "method": "kriging",
            "grid_step_m": "100",
            "bbox_margin_m": "300",
            "input_crs": "EPSG:32631",
            "working_crs": "EPSG:4326",
        },
        files={
            "gcps_file": ("gcps.csv", gcps_csv, "text/csv"),
            "trajectory_file": ("trajectory.csv", invalid_trajectory_csv, "text/csv"),
        },
    )

    assert response.status_code == 400
    assert "Colonnes trajectoire manquantes" in response.json()["detail"]
