from __future__ import annotations

import numpy as np
import pandas as pd

from .exceptions import QualityValidationError
from .geoid_modeler import GeoidModeler
from .models import GeoidGrid, ModelParameters, QualityMetrics, QualityReport


class QualityValidator:
    """Quality-control layer for computed geoid models."""

    def __init__(self, coordinate_unit: str) -> None:
        """Initialize the validator.

        Args:
            coordinate_unit: Working unit used by the modeler.
        """
        self.modeler = GeoidModeler(coordinate_unit=coordinate_unit)

    def evaluate(
        self,
        gcps: pd.DataFrame,
        trajectory: pd.DataFrame,
        grid: GeoidGrid,
        parameters: ModelParameters,
    ) -> QualityReport:
        """Produce a quality report for a workflow execution.

        Args:
            gcps: Persisted GCP dataframe.
            trajectory: Persisted trajectory dataframe.
            grid: Computed hybrid grid.
            parameters: Modeling parameters.

        Returns:
            Quality report with metrics and warnings.
        """
        if gcps.shape[0] < 3:
            raise QualityValidationError("Au moins 3 GCPs sont requis pour la validation.")

        residuals = gcps["delta_n"].to_numpy(dtype=np.float64)
        loo_errors = self._leave_one_out_errors(gcps=gcps, parameters=parameters)
        abs_errors = np.abs(loo_errors)
        grid_rows, grid_cols = grid.definition.shape

        metrics = QualityMetrics(
            gcp_count=int(gcps.shape[0]),
            trajectory_point_count=int(trajectory.shape[0]),
            grid_rows=int(grid_rows),
            grid_cols=int(grid_cols),
            residual_mean_m=float(np.mean(residuals)),
            residual_std_m=float(np.std(residuals, ddof=0)),
            residual_min_m=float(np.min(residuals)),
            residual_max_m=float(np.max(residuals)),
            leave_one_out_rmse_m=float(np.sqrt(np.mean(np.square(loo_errors)))),
            leave_one_out_mae_m=float(np.mean(abs_errors)),
            within_5cm_ratio=float(np.mean(abs_errors <= 0.05)),
        )
        return QualityReport(metrics=metrics, warnings=self._build_warnings(metrics))

    def _leave_one_out_errors(
        self,
        gcps: pd.DataFrame,
        parameters: ModelParameters,
    ) -> np.ndarray:
        """Compute leave-one-out prediction errors.

        Args:
            gcps: GCP dataframe.
            parameters: Modeling parameters.

        Returns:
            Vector of prediction errors.
        """
        errors: list[float] = []
        for held_out_index in range(gcps.shape[0]):
            training_gcps = gcps.drop(index=held_out_index).reset_index(drop=True)
            target_row = gcps.iloc[[held_out_index]]
            predicted = self.modeler.predict_residuals(
                gcps=training_gcps,
                parameters=parameters,
                target_x=target_row["x"].to_numpy(dtype=np.float64),
                target_y=target_row["y"].to_numpy(dtype=np.float64),
            )
            observed = target_row["delta_n"].to_numpy(dtype=np.float64)
            errors.append(float(predicted[0] - observed[0]))
        return np.asarray(errors, dtype=np.float64)

    def _build_warnings(self, metrics: QualityMetrics) -> list[str]:
        """Build human-readable warnings from metrics.

        Args:
            metrics: Computed metrics.

        Returns:
            Warning messages.
        """
        warnings: list[str] = []
        if metrics.gcp_count < 6:
            warnings.append("Le nombre de GCPs est faible pour une interpolation robuste.")
        if metrics.leave_one_out_rmse_m > 0.05:
            warnings.append("Le RMSE leave-one-out depasse 5 cm.")
        if metrics.within_5cm_ratio < 0.8:
            warnings.append("Moins de 80 % des predictions leave-one-out restent sous 5 cm.")
        return warnings
