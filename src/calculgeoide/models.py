from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


@dataclass(slots=True)
class ProjectMetadata:
    """Container for project-level metadata."""

    project_name: str
    database_path: Path
    crs: str
    input_crs: str = "EPSG:4326"
    coordinate_unit: str = "degrees"
    description: str = ""

    def as_dict(self) -> dict[str, str]:
        """Serialize metadata as a string dictionary.

        Returns:
            Metadata values ready for SQLite persistence.
        """
        return {
            "project_name": self.project_name,
            "database_path": str(self.database_path),
            "crs": self.crs,
            "input_crs": self.input_crs,
            "coordinate_unit": self.coordinate_unit,
            "description": self.description,
        }


@dataclass(slots=True)
class ModelParameters:
    """Interpolation and grid generation parameters."""

    method: str
    grid_step_m: float = 50.0
    bbox_margin_m: float = 250.0
    variogram_model: str = "spherical"
    covariance_range_m: float = 2500.0
    covariance_sigma_m: float = 0.25
    noise_variance_m2: float = 0.0004

    def as_dict(self) -> dict[str, Any]:
        """Serialize model parameters.

        Returns:
            JSON-serializable parameter dictionary.
        """
        return {
            "method": self.method,
            "grid_step_m": self.grid_step_m,
            "bbox_margin_m": self.bbox_margin_m,
            "variogram_model": self.variogram_model,
            "covariance_range_m": self.covariance_range_m,
            "covariance_sigma_m": self.covariance_sigma_m,
            "noise_variance_m2": self.noise_variance_m2,
        }


@dataclass(slots=True)
class GridDefinition:
    """Regular 2D grid definition in original and metric coordinates."""

    x_coords: FloatArray
    y_coords: FloatArray
    mesh_x: FloatArray
    mesh_y: FloatArray
    metric_mesh_x: FloatArray
    metric_mesh_y: FloatArray
    step_x: float
    step_y: float
    coordinate_unit: str

    @property
    def shape(self) -> tuple[int, int]:
        """Return the raster shape as (rows, columns)."""
        return self.mesh_x.shape

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        """Return xmin, ymin, xmax, ymax."""
        return (
            float(self.x_coords.min()),
            float(self.y_coords.min()),
            float(self.x_coords.max()),
            float(self.y_coords.max()),
        )


@dataclass(slots=True)
class GeoidGrid:
    """Hybrid geoid grid and its components."""

    definition: GridDefinition
    hybrid_values: FloatArray
    gravimetric_surface: FloatArray
    delta_surface: FloatArray
    method: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ReprojectionConfig:
    """Explicit coordinate reprojection settings."""

    source_crs: str
    target_crs: str = "EPSG:4326"
    always_xy: bool = True

    def as_dict(self) -> dict[str, Any]:
        """Serialize reprojection settings.

        Returns:
            JSON-serializable reprojection metadata.
        """
        return {
            "source_crs": self.source_crs,
            "target_crs": self.target_crs,
            "always_xy": self.always_xy,
        }


@dataclass(slots=True)
class QualityMetrics:
    """Quality indicators produced after a model run."""

    gcp_count: int
    trajectory_point_count: int
    grid_rows: int
    grid_cols: int
    residual_mean_m: float
    residual_std_m: float
    residual_min_m: float
    residual_max_m: float
    leave_one_out_rmse_m: float
    leave_one_out_mae_m: float
    within_5cm_ratio: float

    def as_dict(self) -> dict[str, float | int]:
        """Serialize metrics as a dictionary."""
        return {
            "gcp_count": self.gcp_count,
            "trajectory_point_count": self.trajectory_point_count,
            "grid_rows": self.grid_rows,
            "grid_cols": self.grid_cols,
            "residual_mean_m": self.residual_mean_m,
            "residual_std_m": self.residual_std_m,
            "residual_min_m": self.residual_min_m,
            "residual_max_m": self.residual_max_m,
            "leave_one_out_rmse_m": self.leave_one_out_rmse_m,
            "leave_one_out_mae_m": self.leave_one_out_mae_m,
            "within_5cm_ratio": self.within_5cm_ratio,
        }


@dataclass(slots=True)
class QualityReport:
    """Quality report for a workflow execution."""

    metrics: QualityMetrics
    warnings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        """Serialize the quality report.

        Returns:
            Dictionary representation used by API and web layers.
        """
        return {
            "metrics": self.metrics.as_dict(),
            "warnings": self.warnings,
        }
