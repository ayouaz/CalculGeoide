from __future__ import annotations

from pathlib import Path

import matplotlib
import pandas as pd

from .models import GeoidGrid


matplotlib.use("Agg")

import matplotlib.pyplot as plt


def plot_validation_map(
    grid: GeoidGrid,
    trajectory: pd.DataFrame,
    gcps: pd.DataFrame,
    output_path: Path | str,
    show_plot: bool = False,
) -> Path:
    """Create a validation plot for the hybrid geoid grid.

    Args:
        grid: Hybrid geoid grid to display.
        trajectory: Mobile mapping system trajectory.
        gcps: Ground control points.
        output_path: Output PNG path.
        show_plot: Whether to display the figure interactively.

    Returns:
        Path to the saved PNG file.
    """
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    figure, axis = plt.subplots(figsize=(12, 5), constrained_layout=True)
    color_mesh = axis.pcolormesh(
        grid.definition.mesh_x,
        grid.definition.mesh_y,
        grid.hybrid_values,
        shading="auto",
        cmap="viridis",
    )
    axis.plot(
        trajectory["x"],
        trajectory["y"],
        color="white",
        linewidth=1.8,
        label="Trajectoire MMS",
    )
    axis.scatter(
        gcps["x"],
        gcps["y"],
        c="red",
        edgecolors="black",
        s=70,
        label="GCPs",
        zorder=3,
    )
    axis.set_title(f"Validation du geoide hybride ({grid.method})")
    axis.set_xlabel("X / Longitude")
    axis.set_ylabel("Y / Latitude")
    axis.legend(loc="upper right")
    colorbar = figure.colorbar(color_mesh, ax=axis)
    colorbar.set_label("Ondulation hybride (m)")
    figure.savefig(output, dpi=200)

    if show_plot:
        plt.show()
    plt.close(figure)
    return output
