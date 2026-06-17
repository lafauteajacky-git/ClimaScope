from __future__ import annotations

import argparse
from pathlib import Path

import geopandas as gpd

from .common import FloodPipelinePaths, ensure_parent


def run_standardize(root_dir: Path, input_path: Path | None = None) -> Path:
    paths = FloodPipelinePaths(root_dir)
    path = input_path or (paths.staging_dir / "ingested_flood_source.parquet")
    gdf = gpd.read_parquet(path)
    if gdf.crs is None:
        raise ValueError("Flood source CRS is missing.")
    gdf = gdf.to_crs("EPSG:4326")
    if "frequency_class" not in gdf.columns:
        gdf["frequency_class"] = None
    if "official_hazard_class" not in gdf.columns:
        gdf["official_hazard_class"] = gdf.get("source_hazard_class")
    gdf["scenario_type"] = "current"
    gdf["scenario_id"] = None
    gdf["native_crs"] = "EPSG:4326"
    output_path = paths.curated_dir / "standardized_flood_source.parquet"
    ensure_parent(output_path)
    gdf.to_parquet(output_path, index=False)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-path")
    parser.add_argument("--root-dir", default=".")
    args = parser.parse_args()
    output = run_standardize(
        root_dir=Path(args.root_dir).resolve(),
        input_path=Path(args.input_path).resolve() if args.input_path else None,
    )
    print(output)


if __name__ == "__main__":
    main()
