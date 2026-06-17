from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import geopandas as gpd

from climate_monitor.application import FloodConfidenceService, FloodScoringService
from climate_monitor.domain import FloodHazardIntensity
from climate_monitor.services.config import load_yaml

from .common import FloodPipelinePaths, ensure_parent


def run_score(
    root_dir: Path,
    input_path: Path | None = None,
    data_version: str = "flood-demo-2026.06",
) -> Path:
    paths = FloodPipelinePaths(root_dir)
    path = input_path or (paths.curated_dir / "standardized_flood_source.parquet")
    gdf = gpd.read_parquet(path)
    scoring_config = load_yaml(root_dir / "config" / "flood_scoring.yml")
    confidence_config = load_yaml(root_dir / "config" / "confidence.yml")
    scoring_service = FloodScoringService(scoring_config)
    confidence_service = FloodConfidenceService(confidence_config)

    rows = []
    for row in gdf.itertuples(index=False):
        intensity = FloodHazardIntensity(
            mechanism_code=row.mechanism_code,
            return_period_years=row.return_period_years,
            frequency_class=row.frequency_class,
            depth_min_m=row.depth_min_m,
            depth_max_m=row.depth_max_m,
            velocity_class=row.velocity_class,
            duration_class=row.duration_class,
            water_type=row.water_type,
            source_hazard_class=row.source_hazard_class,
            source_regulatory_zone=row.source_regulatory_zone,
            source_name=row.source_name,
            source_date=str(row.source_date),
            source_resolution_m=row.source_resolution_m,
            native_crs=row.native_crs,
            data_status=row.data_status,
            coverage_status="covered" if row.coverage_status == "covered" else "partial",
        )
        assessment = scoring_service.score_intensity(intensity)
        hazard_confidence = confidence_service.compute_hazard_confidence(
            scoring_service.aggregate([assessment], data_version=data_version)
        )
        rows.append(
            {
                "spatial_id": row.spatial_id,
                "department_code": row.department_code,
                "hazard_code": "flood",
                "mechanism_code": row.mechanism_code,
                "scenario_type": row.scenario_type,
                "scenario_id": row.scenario_id,
                "applicable": row.applicable,
                "available": assessment.available,
                "coverage_status": row.coverage_status,
                "frequency_score": assessment.frequency_score,
                "depth_score": assessment.depth_score,
                "dynamics_score": assessment.dynamics_score,
                "duration_score": assessment.duration_score,
                "hazard_score": assessment.hazard_score,
                "hazard_confidence_score": hazard_confidence,
                "return_period_years": row.return_period_years,
                "depth_min_m": row.depth_min_m,
                "depth_max_m": row.depth_max_m,
                "velocity_class": row.velocity_class,
                "duration_class": row.duration_class,
                "water_type": row.water_type,
                "dominant_source": row.source_name,
                "source_class": row.source_hazard_class,
                "source_name": row.source_name,
                "source_date": str(row.source_date),
                "source_resolution_m": row.source_resolution_m,
                "native_resolution_m": row.source_resolution_m,
                "effective_resolution_m": row.source_resolution_m,
                "data_status": row.data_status,
                "methodology_version": scoring_config["metadata"]["methodology_version"],
                "data_version": data_version,
                "config_version": scoring_config["metadata"]["config_version"],
                "created_at": datetime.now(UTC).isoformat(),
                "source_regulatory_zone": row.source_regulatory_zone,
                "official_hazard_class": row.official_hazard_class,
                "attributes": json.dumps(
                    {
                        "frequency_class": row.frequency_class,
                        "native_crs": row.native_crs,
                        "missing_components": assessment.missing_components,
                    }
                ),
                "geometry": row.geometry,
            }
        )

    output_gdf = gpd.GeoDataFrame(rows, geometry="geometry", crs=gdf.crs)
    output_path = paths.curated_dir / "scored_flood_source.parquet"
    ensure_parent(output_path)
    output_gdf.to_parquet(output_path, index=False)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-path")
    parser.add_argument("--root-dir", default=".")
    parser.add_argument("--data-version", default="flood-demo-2026.06")
    args = parser.parse_args()
    output = run_score(
        root_dir=Path(args.root_dir).resolve(),
        input_path=Path(args.input_path).resolve() if args.input_path else None,
        data_version=args.data_version,
    )
    print(output)


if __name__ == "__main__":
    main()
