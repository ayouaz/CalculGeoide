from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from .exceptions import CalculGeoideError
from .models import ProjectMetadata
from .service import GeodeticWorkflowService, WorkflowRequest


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
        "--input-crs",
        default="EPSG:4326",
        help="CRS des donnees entrantes, par exemple EPSG:32631.",
    )
    parser.add_argument(
        "--working-crs",
        default="EPSG:4326",
        help="CRS geographique de travail utilise pour le calcul et l'export GTX.",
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
        crs=arguments.working_crs,
        input_crs=arguments.input_crs,
        coordinate_unit="degrees",
        description="Projet geodesique LiDAR mobile pour audit topographique autoroutier.",
    )
    request = WorkflowRequest(
        project_name=arguments.project_name,
        output_dir=output_dir,
        database_path=database_path,
        method=arguments.method,
        grid_step_m=arguments.grid_step_m,
        bbox_margin_m=arguments.bbox_margin_m,
        input_crs=arguments.input_crs,
        working_crs=arguments.working_crs,
        show_plot=arguments.show_plot,
    )
    service = GeodeticWorkflowService(metadata=metadata)
    artifacts = service.run(request)
    result = artifacts.as_path_dict()
    rmse = artifacts.quality_report.metrics.leave_one_out_rmse_m
    print(f"RMSE leave-one-out: {rmse:.4f} m")
    return result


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
