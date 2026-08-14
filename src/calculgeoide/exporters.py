from __future__ import annotations

import struct
from pathlib import Path

import numpy as np

from .exceptions import ExportError
from .models import GeoidGrid


class GridExporter:
    """Export regular hybrid geoid grids to BIN/HDR and GTX."""

    def to_bin(self, grid: GeoidGrid, output_base: Path | str) -> tuple[Path, Path]:
        """Export the grid to a raw binary matrix plus ASCII header.

        Args:
            grid: Regular hybrid grid.
            output_base: Output stem without enforced suffix.

        Returns:
            Paths to the binary file and its header.

        Raises:
            ExportError: If the grid is invalid.
        """
        self._validate_grid(grid)
        base_path = Path(output_base)
        base_path.parent.mkdir(parents=True, exist_ok=True)

        binary_path = base_path.with_suffix(".bin")
        header_path = base_path.with_suffix(".hdr")
        values = np.asarray(grid.hybrid_values, dtype="<f4")
        values.tofile(binary_path)

        nrows, ncols = grid.definition.shape
        header_content = "\n".join(
            [
                "LAYOUT BIL",
                f"NROWS {nrows}",
                f"NCOLS {ncols}",
                "NBANDS 1",
                "NBITS 32",
                "PIXELTYPE FLOAT",
                "BYTEORDER I",
                f"XMIN {grid.definition.bounds[0]:.12f}",
                f"YMIN {grid.definition.bounds[1]:.12f}",
                f"XDIM {grid.definition.step_x:.12f}",
                f"YDIM {grid.definition.step_y:.12f}",
                "VALUEORDER ROW_MAJOR_FROM_LOWER_LEFT",
            ]
        )
        header_path.write_text(header_content, encoding="utf-8")
        return binary_path, header_path

    def to_gtx(self, grid: GeoidGrid, output_path: Path | str) -> Path:
        """Export the grid to NOAA/PROJ GTX.

        Args:
            grid: Regular hybrid grid in geographic coordinates.
            output_path: Destination GTX path.

        Returns:
            Created GTX path.

        Raises:
            ExportError: If the grid cannot be exported to GTX.
        """
        self._validate_grid(grid)
        if grid.definition.coordinate_unit != "degrees":
            raise ExportError(
                "Le format GTX requiert des coordonnees geographiques en degres."
            )

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        nrows, ncols = grid.definition.shape
        south_lat = float(grid.definition.y_coords.min())
        west_lon = float(grid.definition.x_coords.min())
        lat_step = float(grid.definition.step_y)
        lon_step = float(grid.definition.step_x)

        header = struct.pack(
            ">ddddii",
            south_lat,
            west_lon if west_lon >= 0.0 else west_lon + 360.0,
            lat_step,
            lon_step,
            nrows,
            ncols,
        )
        data = np.asarray(grid.hybrid_values, dtype=">f4")
        with path.open("wb") as stream:
            stream.write(header)
            data.tofile(stream)
        return path

    def _validate_grid(self, grid: GeoidGrid) -> None:
        """Validate a candidate export grid.

        Args:
            grid: Grid to validate.

        Raises:
            ExportError: If the grid shape is invalid.
        """
        if grid.hybrid_values.ndim != 2:
            raise ExportError("La grille a exporter doit etre strictement 2D.")
        if grid.definition.shape != grid.hybrid_values.shape:
            raise ExportError("Les dimensions de la grille ne correspondent pas a sa definition.")
        if grid.hybrid_values.shape[0] < 2 or grid.hybrid_values.shape[1] < 2:
            raise ExportError("Une exportation de grille requiert au moins 2 lignes et 2 colonnes.")
