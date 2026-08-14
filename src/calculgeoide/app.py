from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from .exporters import GridExporter
from .exceptions import CalculGeoideError
from .geoid_modeler import GeoidModeler
from .mock_data import generate_mock_geodetic_dataset, write_gcps_ascii
from .models import ModelParameters, ProjectMetadata
from .project_manager import ProjectManager
from .visualization import plot_validation_map


def build_argument_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser.

    Returns:
        Configured argument parser.
    """
    parser = argparse.ArgumentParser(
        description="Gestion de projet geodesique et modele de geoide hybride."
    )
    parser.add_argument(
        "--project-name",
        default="Audit_LiDAR_Autoroute_Est_Ouest",
        help="Nom du projet geodesique.",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs",
        help="Repertoire de sortie pour la base, les exports et la figure.",
    )
    parser.add_argument(
        "--database",
        default="outputs/geoid_project.sqlite",
        help="Chemin de la base SQLite du projet.",
    )
    parser.add_argument(
        "--method",
        choices=("kriging", "lsc"),
        default="kriging",
        help="Methode d'interpolation du residu delta_N.",
    )
    parser.add_argument(
        "--grid-step-m",
        type=float,
        default=50.0,
        help="Pas de grille en metres.",
    )
    parser.add_argument(
        "--bbox-margin-m",
        type=float,
        default=250.0,
        help="Marge autour de la trajectoire en metres.",
    )
    parser.add_argument(
        "--show-plot",
        action="store_true",
        help="Afficher la figure Matplotlib en plus de l'enregistrer.",
    )
    return parser


def run_workflow(arguments: argparse.Namespace) -> dict[str, Path]:
    """Run the full project workflow end-to-end.

    Args:
        arguments: Parsed CLI arguments.

    Returns:
        Mapping of generated artifact names to paths.
    """
    output_dir = Path(arguments.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    database_path = Path(arguments.database)
    database_path.parent.mkdir(parents=True, exist_ok=True)

    metadata = ProjectMetadata(
        project_name=arguments.project_name,
        database_path=database_path,
        crs="EPSG:4326",
        coordinate_unit="degrees",
        description="Projet geodesique LiDAR mobile pour audit topographique autoroutier.",
    )
    project_manager = ProjectManager(metadata=metadata)

    mock_gcps, mock_trajectory = generate_mock_geodetic_dataset()
    ascii_gcps_path = write_gcps_ascii(mock_gcps, output_dir / "mock_gcps.csv")
    project_manager.replace_trajectory(mock_trajectory)
    imported_gcps = project_manager.import_gcps_from_ascii(ascii_gcps_path)
    gcps_from_db = project_manager.load_gcps_from_sqlite()
    trajectory_from_db = project_manager.load_trajectory_from_sqlite()

    parameters = ModelParameters(
        method=arguments.method,
        grid_step_m=arguments.grid_step_m,
        bbox_margin_m=arguments.bbox_margin_m,
    )
    project_manager.save_model_parameters(parameters)

    modeler = GeoidModeler(coordinate_unit=metadata.coordinate_unit)
    grid = modeler.build_hybrid_grid(
        gcps=gcps_from_db,
        trajectory=trajectory_from_db,
        parameters=parameters,
    )

    exporter = GridExporter()
    bin_path, hdr_path = exporter.to_bin(grid, output_dir / "hybrid_geoid_grid")
    gtx_path = exporter.to_gtx(grid, output_dir / "hybrid_geoid_grid.gtx")
    figure_path = plot_validation_map(
        grid=grid,
        trajectory=trajectory_from_db,
        gcps=imported_gcps,
        output_path=output_dir / "hybrid_geoid_validation.png",
        show_plot=arguments.show_plot,
    )
    return {
        "database": database_path,
        "ascii_gcps": ascii_gcps_path,
        "bin": bin_path,
        "hdr": hdr_path,
        "gtx": gtx_path,
        "figure": figure_path,
    }


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint.

    Args:
        argv: Optional CLI arguments.

    Returns:
        Process exit code.
    """
    parser = build_argument_parser()
    arguments = parser.parse_args(argv)
    try:
        artifacts = run_workflow(arguments)
    except CalculGeoideError as exc:
        print(f"Erreur applicative: {exc}", file=sys.stderr)
        return 1

    print("Workflow geodesique termine.")
    for label, path in artifacts.items():
        print(f"{label}: {path}")
    return 0
