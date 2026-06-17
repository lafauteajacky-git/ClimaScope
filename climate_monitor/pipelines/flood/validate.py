from __future__ import annotations

import argparse
from pathlib import Path

import geopandas as gpd

from .common import FloodPipelinePaths, write_json


def run_validate(root_dir: Path, input_path: Path | None = None) -> tuple[Path, dict]:
    paths = FloodPipelinePaths(root_dir)
    path = input_path or (paths.staging_dir / "ingested_flood_source.parquet")
    gdf = gpd.read_parquet(path)
    if gdf.crs is None:
        raise ValueError("Flood source CRS is missing.")
    invalid_geometries = int((~gdf.geometry.is_valid).sum())
    report = {
        "input_path": str(path),
        "feature_count": int(len(gdf)),
        "invalid_geometries": invalid_geometries,
        "crs": str(gdf.crs),
        "duplicate_spatial_ids": int(gdf["spatial_id"].duplicated().sum()),
    }
    output_path = paths.staging_dir / "validation_report.json"
    write_json(output_path, report)
    return output_path, report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-path")
    parser.add_argument("--root-dir", default=".")
    args = parser.parse_args()
    output_path, _report = run_validate(
        root_dir=Path(args.root_dir).resolve(),
        input_path=Path(args.input_path).resolve() if args.input_path else None,
    )
    print(output_path)


if __name__ == "__main__":
    main()
