from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd
from pyproj import CRS, Transformer

from .exceptions import ReprojectionError
from .models import ReprojectionConfig


@dataclass(slots=True)
class ReprojectionService:
    """Explicit reprojection layer based on ``pyproj``."""

    config: ReprojectionConfig
    source: CRS = field(init=False)
    target: CRS = field(init=False)
    transformer: Transformer = field(init=False)

    def __post_init__(self) -> None:
        """Validate CRS definitions and create the transformer."""
        try:
            self.source = CRS.from_user_input(self.config.source_crs)
            self.target = CRS.from_user_input(self.config.target_crs)
            self.transformer = Transformer.from_crs(
                self.source,
                self.target,
                always_xy=self.config.always_xy,
            )
        except Exception as exc:  # pragma: no cover - pyproj raises heterogeneous errors
            raise ReprojectionError("Impossible d'initialiser la reprojection CRS.") from exc

    @property
    def is_identity(self) -> bool:
        """Tell whether the reprojection is a no-op."""
        return self.source == self.target

    @property
    def target_is_geographic(self) -> bool:
        """Tell whether the target CRS is geographic."""
        return bool(self.target.is_geographic)

    def reproject_frame(
        self,
        frame: pd.DataFrame,
        x_column: str = "x",
        y_column: str = "y",
    ) -> pd.DataFrame:
        """Reproject a dataframe containing x/y coordinates.

        Args:
            frame: Input dataframe.
            x_column: Name of the x column.
            y_column: Name of the y column.

        Returns:
            Reprojected dataframe copy.
        """
        if x_column not in frame.columns or y_column not in frame.columns:
            raise ReprojectionError(
                f"Colonnes de coordonnees introuvables: {x_column}, {y_column}"
            )
        if self.is_identity:
            return frame.copy()

        x_values = pd.to_numeric(frame[x_column], errors="raise")
        y_values = pd.to_numeric(frame[y_column], errors="raise")
        try:
            projected_x, projected_y = self.transformer.transform(
                x_values.to_numpy(),
                y_values.to_numpy(),
            )
        except Exception as exc:  # pragma: no cover - pyproj raises heterogeneous errors
            raise ReprojectionError("La reprojection des coordonnees a echoue.") from exc

        result = frame.copy()
        result[x_column] = projected_x
        result[y_column] = projected_y
        return result

    def ensure_target_is_geographic(self) -> None:
        """Ensure the target CRS is suitable for GTX export."""
        if not self.target_is_geographic:
            raise ReprojectionError(
                "Le CRS cible doit etre geographique pour permettre l'export GTX."
            )
