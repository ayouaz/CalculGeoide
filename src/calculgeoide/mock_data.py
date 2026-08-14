from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def generate_mock_geodetic_dataset(
    gcp_count: int = 11,
    trajectory_point_count: int = 251,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Generate a synthetic 25 km east-west survey corridor.

    Args:
        gcp_count: Number of simulated ground control points.
        trajectory_point_count: Number of trajectory vertices.
        seed: Random generator seed.

    Returns:
        Tuple of GCP dataframe and trajectory dataframe.
    """
    if gcp_count < 3:
        raise ValueError("Au moins 3 GCPs sont requis pour la simulation.")
    if trajectory_point_count < 10:
        raise ValueError("La trajectoire doit contenir au moins 10 sommets.")

    rng = np.random.default_rng(seed)
    total_length_m = 25_000.0
    stations = np.linspace(0.0, total_length_m, trajectory_point_count, dtype=np.float64)

    latitude_origin = 36.0
    longitude_origin = 2.0
    meters_per_degree_lon = 111_320.0 * np.cos(np.deg2rad(latitude_origin))
    delta_longitude = total_length_m / meters_per_degree_lon

    trajectory_x = longitude_origin + (stations / total_length_m) * delta_longitude
    lateral_offset_m = 80.0 * np.sin((stations / total_length_m) * 2.5 * np.pi)
    trajectory_y = latitude_origin + lateral_offset_m / 110_540.0

    trajectory = pd.DataFrame(
        {
            "station": stations,
            "x": trajectory_x,
            "y": trajectory_y,
        }
    )

    gcp_stations = np.linspace(0.0, total_length_m, gcp_count, dtype=np.float64)
    gcp_x = np.interp(gcp_stations, trajectory["station"], trajectory["x"])
    gcp_y = np.interp(gcp_stations, trajectory["station"], trajectory["y"])

    normalized_distance = gcp_stations / total_length_m
    n_grav = 32.45 + 0.35 * normalized_distance + 0.05 * np.sin(2.0 * np.pi * normalized_distance)
    orthometric_height = 135.0 + 0.008 * gcp_stations + 0.4 * np.sin(np.pi * normalized_distance)
    delta_n = (
        0.12 * np.sin(2.0 * np.pi * normalized_distance)
        + 0.04 * np.cos(3.0 * np.pi * normalized_distance)
        + rng.normal(0.0, 0.01, size=gcp_count)
    )
    ellipsoidal_height = orthometric_height + n_grav + delta_n
    sigma = np.full(gcp_count, 0.02, dtype=np.float64)

    gcps = pd.DataFrame(
        {
            "name": [f"GCP_{index:02d}" for index in range(1, gcp_count + 1)],
            "x": gcp_x,
            "y": gcp_y,
            "h_gnss": ellipsoidal_height,
            "h_niv": orthometric_height,
            "n_grav": n_grav,
            "sigma": sigma,
        }
    )
    return gcps, trajectory


def write_gcps_ascii(gcps: pd.DataFrame, output_path: Path | str) -> Path:
    """Write GCPs to a CSV file for the ASCII import workflow.

    Args:
        gcps: GCP dataframe.
        output_path: Target CSV file path.

    Returns:
        Path to the created file.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    gcps.to_csv(path, index=False)
    return path
