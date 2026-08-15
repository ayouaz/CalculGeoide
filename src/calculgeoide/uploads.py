from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .project_manager import ProjectManager


@dataclass(slots=True)
class UploadedDatasetBundle:
    """Validated uploaded datasets ready for modeling."""

    gcps: pd.DataFrame
    trajectory: pd.DataFrame

    def summary(self) -> dict[str, int]:
        """Return row counts for the uploaded files."""
        return {
            "gcp_rows": int(self.gcps.shape[0]),
            "trajectory_rows": int(self.trajectory.shape[0]),
        }


class UploadedFileValidator:
    """Validate uploaded terrain CSV/TXT files before running calculations."""

    def __init__(self, project_manager: ProjectManager) -> None:
        """Initialize the validator.

        Args:
            project_manager: Project manager exposing schema validation rules.
        """
        self.project_manager = project_manager

    def from_bytes(
        self,
        gcps_content: bytes,
        trajectory_content: bytes,
    ) -> UploadedDatasetBundle:
        """Parse and validate uploaded ASCII content.

        Args:
            gcps_content: GCP CSV/TXT bytes.
            trajectory_content: Trajectory CSV/TXT bytes.

        Returns:
            Validated dataframe bundle.
        """
        gcps = self.project_manager.load_gcps_from_bytes(gcps_content)
        trajectory = self.project_manager.load_trajectory_from_bytes(trajectory_content)
        return UploadedDatasetBundle(gcps=gcps, trajectory=trajectory)
