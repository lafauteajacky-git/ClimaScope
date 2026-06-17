from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd

from .common import FloodPipelinePaths, write_json


def run_quality_report(root_dir: Path, input_path: Path | None = None) -> Path:
    paths = FloodPipelinePaths(root_dir)
    path = input_path or (paths.curated_dir / "scored_flood_source.parquet")
    gdf = gpd.read_parquet(path)
    report = {
        "feature_count": int(len(gdf)),
        "invalid_geometries": int((~gdf.geometry.is_valid).sum()),
        "score_out_of_bounds": int(
            ((gdf["hazard_score"] < 0) | (gdf["hazard_score"] > 100)).fillna(False).sum()
        ),
        "missing_component_rows": int(
            gdf["attributes"]
            .apply(lambda item: bool(json.loads(item).get("missing_components")))
            .sum()
        ),
        "entities_by_mechanism": gdf["mechanism_code"].value_counts().to_dict(),
        "entities_by_confidence_band": {
            "low": int((gdf["hazard_confidence_score"] < 40).sum()),
            "medium": int(
                (
                    (gdf["hazard_confidence_score"] >= 40)
                    & (gdf["hazard_confidence_score"] < 70)
                ).sum()
            ),
            "high": int((gdf["hazard_confidence_score"] >= 70).sum()),
        },
    }
    output_path = paths.curated_dir / "quality_report.json"
    write_json(output_path, report)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-path")
    parser.add_argument("--root-dir", default=".")
    args = parser.parse_args()
    output = run_quality_report(
        root_dir=Path(args.root_dir).resolve(),
        input_path=Path(args.input_path).resolve() if args.input_path else None,
    )
    print(output)


if __name__ == "__main__":
    main()
