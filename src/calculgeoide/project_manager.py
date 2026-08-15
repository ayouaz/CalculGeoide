from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from typing import Any, Iterator

import pandas as pd

from .exceptions import DataValidationError, DatabaseLockError
from .models import ModelParameters, ProjectMetadata


class ProjectManager:
    """Manage project persistence in SQLite and ASCII inputs."""

    REQUIRED_GCP_COLUMNS: tuple[str, ...] = (
        "name",
        "x",
        "y",
        "h_gnss",
        "h_niv",
        "n_grav",
        "sigma",
    )

    REQUIRED_TRAJECTORY_COLUMNS: tuple[str, ...] = ("station", "x", "y")

    def __init__(self, metadata: ProjectMetadata, sqlite_timeout_s: float = 10.0) -> None:
        """Initialize the project manager and database schema.

        Args:
            metadata: Project metadata persisted in SQLite.
            sqlite_timeout_s: SQLite connection timeout in seconds.
        """
        self.metadata = metadata
        self.sqlite_timeout_s = sqlite_timeout_s
        self.metadata.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()
        self.save_metadata()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a SQLite connection with lock-aware error handling.

        Yields:
            Active SQLite connection.

        Raises:
            DatabaseLockError: If the database is locked.
        """
        try:
            connection = sqlite3.connect(
                self.metadata.database_path,
                timeout=self.sqlite_timeout_s,
            )
            connection.row_factory = sqlite3.Row
            yield connection
            connection.commit()
        except sqlite3.OperationalError as exc:
            if "locked" in str(exc).lower():
                raise DatabaseLockError(
                    f"La base SQLite est verrouillee: {self.metadata.database_path}"
                ) from exc
            raise
        finally:
            if "connection" in locals():
                connection.close()

    def _ensure_schema(self) -> None:
        """Create the SQLite schema if it does not exist."""
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS project_metadata (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS gcps (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    x REAL NOT NULL,
                    y REAL NOT NULL,
                    h_gnss REAL NOT NULL,
                    h_niv REAL NOT NULL,
                    n_grav REAL NOT NULL,
                    sigma REAL NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS trajectory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    station REAL NOT NULL,
                    x REAL NOT NULL,
                    y REAL NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS model_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    method TEXT NOT NULL,
                    parameters_json TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def save_metadata(self) -> None:
        """Persist project metadata."""
        records = [(key, value) for key, value in self.metadata.as_dict().items()]
        with self._connect() as connection:
            connection.executemany(
                "INSERT OR REPLACE INTO project_metadata (key, value) VALUES (?, ?)",
                records,
            )

    def save_model_parameters(self, parameters: ModelParameters) -> None:
        """Persist a model execution configuration.

        Args:
            parameters: Parameters used for the current model run.
        """
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO model_runs (method, parameters_json) VALUES (?, ?)",
                (parameters.method, json.dumps(parameters.as_dict(), sort_keys=True)),
            )

    def import_gcps_from_ascii(self, ascii_path: Path | str) -> pd.DataFrame:
        """Read GCPs from ASCII and persist them in SQLite.

        Args:
            ascii_path: CSV or TXT file containing the required GCP columns.

        Returns:
            Normalized GCP dataframe.
        """
        gcps = self.load_gcps_from_ascii(ascii_path)
        self.replace_gcps(gcps)
        return gcps

    def load_gcps_from_ascii(self, ascii_path: Path | str) -> pd.DataFrame:
        """Load and validate GCPs from an ASCII file.

        Args:
            ascii_path: Input CSV or TXT file path.

        Returns:
            Validated GCP dataframe.

        Raises:
            DataValidationError: If mandatory columns are missing.
        """
        path = Path(ascii_path)
        if not path.exists():
            raise DataValidationError(f"Fichier GCP introuvable: {path}")

        frame = pd.read_csv(path, sep=None, engine="python", comment="#")
        normalized = frame.rename(
            columns={
                "X": "x",
                "Y": "y",
                "h": "h_gnss",
                "H": "h_niv",
                "H_niv": "h_niv",
                "h_niv": "h_niv",
                "N_grav": "n_grav",
                "N": "n_grav",
                "Name": "name",
                "Sigma": "sigma",
            }
        )
        if "sigma" not in normalized.columns:
            normalized["sigma"] = 0.02
        return self._validate_gcps(normalized)

    def load_gcps_from_bytes(self, content: bytes) -> pd.DataFrame:
        """Load and validate GCPs from uploaded ASCII content.

        Args:
            content: CSV or TXT file bytes.

        Returns:
            Validated GCP dataframe.
        """
        frame = pd.read_csv(BytesIO(content), sep=None, engine="python", comment="#")
        normalized = frame.rename(
            columns={
                "X": "x",
                "Y": "y",
                "h": "h_gnss",
                "H": "h_niv",
                "H_niv": "h_niv",
                "h_niv": "h_niv",
                "N_grav": "n_grav",
                "N": "n_grav",
                "Name": "name",
                "Sigma": "sigma",
            }
        )
        if "sigma" not in normalized.columns:
            normalized["sigma"] = 0.02
        return self._validate_gcps(normalized)

    def replace_gcps(self, gcps: pd.DataFrame) -> None:
        """Replace all persisted GCPs.

        Args:
            gcps: Validated GCP dataframe.
        """
        validated = self._validate_gcps(gcps)
        records = list(
            validated[list(self.REQUIRED_GCP_COLUMNS)].itertuples(index=False, name=None)
        )
        with self._connect() as connection:
            connection.execute("DELETE FROM gcps")
            connection.executemany(
                """
                INSERT INTO gcps (name, x, y, h_gnss, h_niv, n_grav, sigma)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                records,
            )

    def load_gcps_from_sqlite(self) -> pd.DataFrame:
        """Load GCPs from SQLite.

        Returns:
            GCP dataframe including delta_n.
        """
        with self._connect() as connection:
            frame = pd.read_sql_query(
                """
                SELECT name, x, y, h_gnss, h_niv, n_grav, sigma
                FROM gcps
                ORDER BY id
                """,
                connection,
            )
        validated = self._validate_gcps(frame)
        validated["delta_n"] = (validated["h_gnss"] - validated["h_niv"]) - validated["n_grav"]
        return validated

    def replace_trajectory(self, trajectory: pd.DataFrame) -> None:
        """Replace all persisted trajectory points.

        Args:
            trajectory: Trajectory dataframe with station, x and y columns.
        """
        validated = self._validate_trajectory(trajectory)
        records = list(
            validated[list(self.REQUIRED_TRAJECTORY_COLUMNS)].itertuples(index=False, name=None)
        )
        with self._connect() as connection:
            connection.execute("DELETE FROM trajectory")
            connection.executemany(
                "INSERT INTO trajectory (station, x, y) VALUES (?, ?, ?)",
                records,
            )

    def load_trajectory_from_sqlite(self) -> pd.DataFrame:
        """Load the persisted trajectory.

        Returns:
            Trajectory dataframe ordered by station.
        """
        with self._connect() as connection:
            frame = pd.read_sql_query(
                "SELECT station, x, y FROM trajectory ORDER BY station",
                connection,
            )
        return self._validate_trajectory(frame)

    def load_trajectory_from_bytes(self, content: bytes) -> pd.DataFrame:
        """Load and validate trajectory points from uploaded ASCII content.

        Args:
            content: CSV or TXT file bytes.

        Returns:
            Validated trajectory dataframe.
        """
        frame = pd.read_csv(BytesIO(content), sep=None, engine="python", comment="#")
        normalized = frame.rename(
            columns={
                "Station": "station",
                "X": "x",
                "Y": "y",
            }
        )
        return self._validate_trajectory(normalized)

    def normalize_gcps_dataframe(self, gcps: pd.DataFrame) -> pd.DataFrame:
        """Validate and normalize a GCP dataframe.

        Args:
            gcps: Candidate dataframe.

        Returns:
            Normalized GCP dataframe.
        """
        return self._validate_gcps(gcps)

    def normalize_trajectory_dataframe(self, trajectory: pd.DataFrame) -> pd.DataFrame:
        """Validate and normalize a trajectory dataframe.

        Args:
            trajectory: Candidate dataframe.

        Returns:
            Normalized trajectory dataframe.
        """
        return self._validate_trajectory(trajectory)

    def load_latest_model_run(self) -> dict[str, Any] | None:
        """Load the latest stored modeling configuration.

        Returns:
            Parameter dictionary or None if no model run exists.
        """
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT method, parameters_json, created_at
                FROM model_runs
                ORDER BY id DESC
                LIMIT 1
                """
            ).fetchone()
        if row is None:
            return None
        return {
            "method": row["method"],
            "parameters": json.loads(row["parameters_json"]),
            "created_at": row["created_at"],
        }

    def _validate_gcps(self, gcps: pd.DataFrame) -> pd.DataFrame:
        """Validate and normalize a GCP dataframe.

        Args:
            gcps: Candidate GCP dataframe.

        Returns:
            Normalized GCP dataframe.

        Raises:
            DataValidationError: If the dataframe is incomplete or empty.
        """
        missing = [column for column in self.REQUIRED_GCP_COLUMNS if column not in gcps.columns]
        if missing:
            raise DataValidationError(
                f"Colonnes GCP manquantes: {', '.join(missing)}"
            )
        if gcps.empty:
            raise DataValidationError("Le jeu de GCPs est vide.")

        normalized = gcps.loc[:, list(self.REQUIRED_GCP_COLUMNS)].copy()
        normalized["name"] = normalized["name"].astype(str)
        numeric_columns = [column for column in self.REQUIRED_GCP_COLUMNS if column != "name"]
        normalized[numeric_columns] = normalized[numeric_columns].apply(pd.to_numeric, errors="raise")
        return normalized.reset_index(drop=True)

    def _validate_trajectory(self, trajectory: pd.DataFrame) -> pd.DataFrame:
        """Validate and normalize a trajectory dataframe.

        Args:
            trajectory: Candidate trajectory dataframe.

        Returns:
            Normalized trajectory dataframe.

        Raises:
            DataValidationError: If the dataframe is incomplete or empty.
        """
        missing = [
            column for column in self.REQUIRED_TRAJECTORY_COLUMNS if column not in trajectory.columns
        ]
        if missing:
            raise DataValidationError(
                f"Colonnes trajectoire manquantes: {', '.join(missing)}"
            )
        if trajectory.empty:
            raise DataValidationError("La trajectoire est vide.")

        normalized = trajectory.loc[:, list(self.REQUIRED_TRAJECTORY_COLUMNS)].copy()
        normalized[list(self.REQUIRED_TRAJECTORY_COLUMNS)] = normalized[
            list(self.REQUIRED_TRAJECTORY_COLUMNS)
        ].apply(pd.to_numeric, errors="raise")
        return normalized.reset_index(drop=True)
