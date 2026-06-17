from __future__ import annotations

import argparse
from pathlib import Path

import geopandas as gpd

from .common import FloodPipelinePaths, ensure_parent, file_checksum, write_json


def run_publish(
    root_dir: Path,
    input_path: Path | None = None,
    force: bool = False,
) -> tuple[list[Path], Path]:
    paths = FloodPipelinePaths(root_dir)
    path = input_path or (paths.curated_dir / "scored_flood_source.parquet")
    gdf = gpd.read_parquet(path)
    if gdf.empty:
        raise ValueError("Flood output is empty.")

    written_files: list[Path] = []
    for department_code, subset in gdf.groupby("department_code"):
        output_path = paths.output_dir / f"department={department_code}" / "part-000.parquet"
        if output_path.exists() and not force:
            raise FileExistsError(f"Output already exists: {output_path}")
        ensure_parent(output_path)
        subset.to_parquet(output_path, index=False)
        written_files.append(output_path)

    manifest = {
        "version_id": gdf["data_version"].iloc[0],
        "methodology_version": gdf["methodology_version"].iloc[0],
        "data_version": gdf["data_version"].iloc[0],
        "config_version": gdf["config_version"].iloc[0],
        "generated_at": gdf["created_at"].max(),
        "sources_used": sorted(gdf["source_name"].unique().tolist()),
        "entity_count": int(len(gdf)),
        "crs": str(gdf.crs),
        "extent": list(gdf.total_bounds),
        "quality_checks": {
            "score_bounds_ok": bool(
                (
                    ((gdf["hazard_score"] >= 0) & (gdf["hazard_score"] <= 100))
                    | gdf["hazard_score"].isna()
                ).all()
            ),
            "no_missing_crs": gdf.crs is not None,
        },
        "files": [
            {"path": str(path.relative_to(root_dir)), "checksum": file_checksum(path)}
            for path in written_files
        ],
    }
    manifest_path = paths.output_dir / "manifest.json"
    write_json(manifest_path, manifest)
    return written_files, manifest_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-path")
    parser.add_argument("--root-dir", default=".")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    files, manifest = run_publish(
        root_dir=Path(args.root_dir).resolve(),
        input_path=Path(args.input_path).resolve() if args.input_path else None,
        force=args.force,
    )
    print(manifest)
    for file_path in files:
        print(file_path)


if __name__ == "__main__":
    main()
