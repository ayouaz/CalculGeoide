from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from pykrige.ok import OrdinaryKriging
from scipy.linalg import solve
from scipy.spatial.distance import cdist

from .exceptions import ModelingError
from .models import FloatArray, GeoidGrid, GridDefinition, ModelParameters


@dataclass(slots=True)
class CoordinateTransformer:
    """Convert geographic coordinates to a local metric frame."""

    x_origin: float
    y_origin: float
    coordinate_unit: str
    meters_per_degree_lon: float
    meters_per_degree_lat: float

    @classmethod
    def from_xy(
        cls,
        x: FloatArray,
        y: FloatArray,
        coordinate_unit: str,
    ) -> "CoordinateTransformer":
        """Create a transformer from known coordinates.

        Args:
            x: X or longitude coordinates.
            y: Y or latitude coordinates.
            coordinate_unit: Either ``degrees`` or ``meters``.

        Returns:
            Configured transformer.
        """
        if coordinate_unit == "meters":
            return cls(
                x_origin=float(np.mean(x)),
                y_origin=float(np.mean(y)),
                coordinate_unit=coordinate_unit,
                meters_per_degree_lon=1.0,
                meters_per_degree_lat=1.0,
            )

        mean_lat_rad = np.deg2rad(float(np.mean(y)))
        return cls(
            x_origin=float(np.mean(x)),
            y_origin=float(np.mean(y)),
            coordinate_unit=coordinate_unit,
            meters_per_degree_lon=111_320.0 * float(np.cos(mean_lat_rad)),
            meters_per_degree_lat=110_540.0,
        )

    def to_metric(self, x: FloatArray, y: FloatArray) -> tuple[FloatArray, FloatArray]:
        """Convert coordinates to the local metric frame.

        Args:
            x: X or longitude coordinates.
            y: Y or latitude coordinates.

        Returns:
            Metric x and y arrays.
        """
        if self.coordinate_unit == "meters":
            return x.astype(np.float64), y.astype(np.float64)
        metric_x = (x - self.x_origin) * self.meters_per_degree_lon
        metric_y = (y - self.y_origin) * self.meters_per_degree_lat
        return metric_x.astype(np.float64), metric_y.astype(np.float64)

    def from_metric(
        self,
        metric_x: FloatArray,
        metric_y: FloatArray,
    ) -> tuple[FloatArray, FloatArray]:
        """Convert metric coordinates back to project coordinates.

        Args:
            metric_x: Local metric x values.
            metric_y: Local metric y values.

        Returns:
            Original x and y arrays.
        """
        if self.coordinate_unit == "meters":
            return metric_x.astype(np.float64), metric_y.astype(np.float64)
        x = (metric_x / self.meters_per_degree_lon) + self.x_origin
        y = (metric_y / self.meters_per_degree_lat) + self.y_origin
        return x.astype(np.float64), y.astype(np.float64)


class InterpolationStrategy(ABC):
    """Base interpolation strategy for delta geoid residuals."""

    @abstractmethod
    def fit(
        self,
        source_points: FloatArray,
        residuals: FloatArray,
        sigmas: FloatArray,
        parameters: ModelParameters,
    ) -> None:
        """Fit the interpolation model."""

    @abstractmethod
    def predict(self, target_points: FloatArray) -> FloatArray:
        """Predict residuals at target points."""


class OrdinaryKrigingStrategy(InterpolationStrategy):
    """PyKrige-based ordinary kriging strategy."""

    def __init__(self) -> None:
        self._model: OrdinaryKriging | None = None

    def fit(
        self,
        source_points: FloatArray,
        residuals: FloatArray,
        sigmas: FloatArray,
        parameters: ModelParameters,
    ) -> None:
        """Fit an ordinary kriging model.

        Args:
            source_points: Sample locations in metric coordinates.
            residuals: Delta geoid residuals.
            sigmas: GCP standard deviations in meters.
            parameters: Kriging configuration.
        """
        _ = sigmas
        self._model = OrdinaryKriging(
            x=source_points[:, 0],
            y=source_points[:, 1],
            z=residuals,
            variogram_model=parameters.variogram_model,
            verbose=False,
            enable_plotting=False,
            coordinates_type="euclidean",
        )

    def predict(self, target_points: FloatArray) -> FloatArray:
        """Predict residuals on target points.

        Args:
            target_points: Target locations in metric coordinates.

        Returns:
            Predicted residuals.

        Raises:
            ModelingError: If the kriging model is not fitted.
        """
        if self._model is None:
            raise ModelingError("Le modele de krigeage n'est pas initialise.")
        predictions, _ = self._model.execute(
            "points",
            target_points[:, 0],
            target_points[:, 1],
        )
        return np.asarray(predictions, dtype=np.float64)


class LeastSquaresCollocationStrategy(InterpolationStrategy):
    """Pure NumPy/SciPy least squares collocation strategy."""

    def __init__(self) -> None:
        self._source_points: FloatArray | None = None
        self._weights: FloatArray | None = None
        self._sigma_squared: float = 0.0
        self._range_m: float = 0.0

    def fit(
        self,
        source_points: FloatArray,
        residuals: FloatArray,
        sigmas: FloatArray,
        parameters: ModelParameters,
    ) -> None:
        """Fit an LSC model using an isotropic Gaussian covariance.

        Args:
            source_points: Sample locations in metric coordinates.
            residuals: Delta geoid residuals.
            sigmas: GCP standard deviations in meters.
            parameters: LSC configuration.
        """
        self._source_points = source_points
        self._sigma_squared = parameters.covariance_sigma_m ** 2
        self._range_m = parameters.covariance_range_m

        covariance_matrix = self._covariance(source_points, source_points)
        noise_matrix = np.diag((sigmas ** 2) + parameters.noise_variance_m2)
        stabilized_system = covariance_matrix + noise_matrix
        self._weights = solve(
            stabilized_system,
            residuals,
            assume_a="pos",
            check_finite=True,
        )

    def predict(self, target_points: FloatArray) -> FloatArray:
        """Predict residuals using the fitted LSC weights.

        Args:
            target_points: Target locations in metric coordinates.

        Returns:
            Predicted residuals.

        Raises:
            ModelingError: If the LSC model is not fitted.
        """
        if self._source_points is None or self._weights is None:
            raise ModelingError("Le modele LSC n'est pas initialise.")
        covariance_targets = self._covariance(target_points, self._source_points)
        return covariance_targets @ self._weights

    def _covariance(self, left: FloatArray, right: FloatArray) -> FloatArray:
        """Compute the covariance matrix with ``cdist``.

        Args:
            left: Left point set.
            right: Right point set.

        Returns:
            Covariance matrix.
        """
        distances = cdist(left, right, metric="euclidean")
        return self._sigma_squared * np.exp(-((distances / self._range_m) ** 2))


class GeoidModeler:
    """Build a hybrid geoid grid from GCPs and a trajectory."""

    def __init__(self, coordinate_unit: str) -> None:
        """Initialize the modeler.

        Args:
            coordinate_unit: Coordinate unit used by project data.
        """
        self.coordinate_unit = coordinate_unit

    def build_hybrid_grid(
        self,
        gcps: pd.DataFrame,
        trajectory: pd.DataFrame,
        parameters: ModelParameters,
    ) -> GeoidGrid:
        """Fit the selected strategy and compute the hybrid grid.

        Args:
            gcps: GCP dataframe loaded from the project.
            trajectory: Trajectory dataframe loaded from the project.
            parameters: Modeling parameters.

        Returns:
            Hybrid geoid grid.
        """
        source_points, residuals, transformer, strategy = self.fit_residual_model(
            gcps=gcps,
            parameters=parameters,
        )

        grid_definition = self.generate_regular_grid(
            trajectory=trajectory,
            grid_step_m=parameters.grid_step_m,
            bbox_margin_m=parameters.bbox_margin_m,
            transformer=transformer,
        )
        target_points = np.column_stack(
            (grid_definition.metric_mesh_x.ravel(), grid_definition.metric_mesh_y.ravel())
        )
        delta_surface = strategy.predict(target_points).reshape(grid_definition.shape)
        gravimetric_surface = self._build_gravimetric_background(
            source_points=source_points,
            n_grav=gcps["n_grav"].to_numpy(dtype=np.float64),
            target_points=target_points,
            shape=grid_definition.shape,
        )
        hybrid_values = gravimetric_surface + delta_surface
        return GeoidGrid(
            definition=grid_definition,
            hybrid_values=hybrid_values,
            gravimetric_surface=gravimetric_surface,
            delta_surface=delta_surface,
            method=parameters.method,
            metadata={
                "project_coordinate_unit": self.coordinate_unit,
                "grid_step_m": parameters.grid_step_m,
                "bbox_margin_m": parameters.bbox_margin_m,
            },
        )

    def fit_residual_model(
        self,
        gcps: pd.DataFrame,
        parameters: ModelParameters,
    ) -> tuple[FloatArray, FloatArray, CoordinateTransformer, InterpolationStrategy]:
        """Fit the interpolation strategy on GCP residuals.

        Args:
            gcps: GCP dataframe loaded from the project.
            parameters: Modeling parameters.

        Returns:
            Source points, residuals, metric transformer and fitted strategy.
        """
        gcps_x = gcps["x"].to_numpy(dtype=np.float64)
        gcps_y = gcps["y"].to_numpy(dtype=np.float64)
        transformer = CoordinateTransformer.from_xy(gcps_x, gcps_y, self.coordinate_unit)
        source_metric_x, source_metric_y = transformer.to_metric(gcps_x, gcps_y)
        source_points = np.column_stack((source_metric_x, source_metric_y))
        residuals = ((gcps["h_gnss"] - gcps["h_niv"]) - gcps["n_grav"]).to_numpy(dtype=np.float64)
        sigmas = gcps["sigma"].to_numpy(dtype=np.float64)

        strategy = self._make_strategy(parameters.method)
        strategy.fit(source_points, residuals, sigmas, parameters)
        return source_points, residuals, transformer, strategy

    def predict_residuals(
        self,
        gcps: pd.DataFrame,
        parameters: ModelParameters,
        target_x: FloatArray,
        target_y: FloatArray,
    ) -> FloatArray:
        """Predict residuals at arbitrary target coordinates.

        Args:
            gcps: GCP dataframe used for model fitting.
            parameters: Modeling parameters.
            target_x: Target x coordinates in project CRS.
            target_y: Target y coordinates in project CRS.

        Returns:
            Predicted delta_N values.
        """
        _, _, transformer, strategy = self.fit_residual_model(gcps=gcps, parameters=parameters)
        metric_x, metric_y = transformer.to_metric(target_x, target_y)
        target_points = np.column_stack((metric_x, metric_y))
        return strategy.predict(target_points)

    def generate_regular_grid(
        self,
        trajectory: pd.DataFrame,
        grid_step_m: float,
        bbox_margin_m: float,
        transformer: CoordinateTransformer,
    ) -> GridDefinition:
        """Generate a regular 2D grid around the trajectory envelope.

        Args:
            trajectory: Trajectory dataframe.
            grid_step_m: Grid step in meters.
            bbox_margin_m: Padding around the trajectory bounding box in meters.
            transformer: Coordinate transformer for metric calculations.

        Returns:
            Grid definition in both coordinate systems.

        Raises:
            ModelingError: If the grid step is invalid.
        """
        if grid_step_m <= 0.0:
            raise ModelingError("Le pas de grille doit etre strictement positif.")

        trajectory_x = trajectory["x"].to_numpy(dtype=np.float64)
        trajectory_y = trajectory["y"].to_numpy(dtype=np.float64)
        metric_x, metric_y = transformer.to_metric(trajectory_x, trajectory_y)

        min_x = float(metric_x.min() - bbox_margin_m)
        max_x = float(metric_x.max() + bbox_margin_m)
        min_y = float(metric_y.min() - bbox_margin_m)
        max_y = float(metric_y.max() + bbox_margin_m)

        x_coords_metric = np.arange(min_x, max_x + grid_step_m, grid_step_m, dtype=np.float64)
        y_coords_metric = np.arange(min_y, max_y + grid_step_m, grid_step_m, dtype=np.float64)
        if x_coords_metric.size < 2 or y_coords_metric.size < 2:
            raise ModelingError("La grille 2D generee doit contenir au moins 2 x 2 noeuds.")

        metric_mesh_x, metric_mesh_y = np.meshgrid(x_coords_metric, y_coords_metric)
        x_coords, _ = transformer.from_metric(x_coords_metric, np.full_like(x_coords_metric, 0.0))
        _, y_coords = transformer.from_metric(np.full_like(y_coords_metric, 0.0), y_coords_metric)
        mesh_x, mesh_y = np.meshgrid(x_coords, y_coords)

        return GridDefinition(
            x_coords=x_coords,
            y_coords=y_coords,
            mesh_x=mesh_x,
            mesh_y=mesh_y,
            metric_mesh_x=metric_mesh_x,
            metric_mesh_y=metric_mesh_y,
            step_x=float(np.mean(np.diff(x_coords))),
            step_y=float(np.mean(np.diff(y_coords))),
            coordinate_unit=self.coordinate_unit,
        )

    def _make_strategy(self, method: str) -> InterpolationStrategy:
        """Instantiate the interpolation strategy.

        Args:
            method: Requested method name.

        Returns:
            Strategy instance.

        Raises:
            ModelingError: If the method is unsupported.
        """
        normalized_method = method.lower().strip()
        if normalized_method == "kriging":
            return OrdinaryKrigingStrategy()
        if normalized_method == "lsc":
            return LeastSquaresCollocationStrategy()
        raise ModelingError(f"Methode d'interpolation inconnue: {method}")

    def _build_gravimetric_background(
        self,
        source_points: FloatArray,
        n_grav: FloatArray,
        target_points: FloatArray,
        shape: tuple[int, int],
    ) -> FloatArray:
        """Approximate the gravimetric geoid with a planar trend.

        Args:
            source_points: Sample points in metric coordinates.
            n_grav: Gravimetric geoid values at GCPs.
            target_points: Grid nodes in metric coordinates.
            shape: Output grid shape.

        Returns:
            Gravimetric geoid surface on the grid.
        """
        source_design = np.column_stack(
            (np.ones(source_points.shape[0]), source_points[:, 0], source_points[:, 1])
        )
        coefficients, _, _, _ = np.linalg.lstsq(source_design, n_grav, rcond=None)
        target_design = np.column_stack(
            (np.ones(target_points.shape[0]), target_points[:, 0], target_points[:, 1])
        )
        return (target_design @ coefficients).reshape(shape)
