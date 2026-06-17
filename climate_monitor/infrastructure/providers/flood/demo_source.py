from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import geopandas as gpd


@dataclass(slots=True)
class DemoFloodSourceProvider:
    input_path: Path

    def read(self) -> gpd.GeoDataFrame:
        return gpd.read_file(self.input_path)
