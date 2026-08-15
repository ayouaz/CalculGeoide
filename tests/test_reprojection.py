from __future__ import annotations

import pandas as pd

from calculgeoide.models import ReprojectionConfig
from calculgeoide.reprojection import ReprojectionService


def test_reprojection_round_trip_between_geographic_and_projected() -> None:
    geographic = pd.DataFrame(
        {
            "x": [2.0000, 2.0500],
            "y": [36.0000, 36.0100],
        }
    )

    to_projected = ReprojectionService(
        ReprojectionConfig(source_crs="EPSG:4326", target_crs="EPSG:32631")
    )
    to_geographic = ReprojectionService(
        ReprojectionConfig(source_crs="EPSG:32631", target_crs="EPSG:4326")
    )

    projected = to_projected.reproject_frame(geographic)
    restored = to_geographic.reproject_frame(projected)

    assert restored["x"].round(6).tolist() == geographic["x"].round(6).tolist()
    assert restored["y"].round(6).tolist() == geographic["y"].round(6).tolist()
