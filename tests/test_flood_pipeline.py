from __future__ import annotations

import math
import shutil
from datetime import UTC, datetime
from pathlib import Path

import pytest

from climate_monitor.infrastructure.repositories import DuckDbSpatialRepository
from climate_monitor.pipelines.flood.publish import run_publish
from climate_monitor.pipelines.flood.run import run_pipeline

ROOT_DIR = Path(__file__).resolve().parents[1]


def build_temp_project(tmp_path: Path) -> Path:
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    for file_name in [
        "data_paths.yml",
        "flood_scoring.yml",
        "flood_department_profiles.yml",
        "flood_vulnerability.yml",
        "confidence.yml",
        "source_priority.yml",
    ]:
        shutil.copy(ROOT_DIR / "config" / file_name, tmp_path / "config" / file_name)
    fixture_target = tmp_path / "tests" / "fixtures" / "flood"
    fixture_target.mkdir(parents=True, exist_ok=True)
    shutil.copy(
        ROOT_DIR / "tests" / "fixtures" / "flood" / "flood_demo_source.geojson",
        fixture_target / "flood_demo_source.geojson",
    )
    return tmp_path


def test_pipeline_runs_and_generates_manifest(tmp_path: Path) -> None:
    root_dir = build_temp_project(tmp_path)
    result = run_pipeline(root_dir=root_dir, force=True)
    assert Path(result["manifest"]).exists()
    assert Path(result["published_files"][0]).exists()


def test_pipeline_refuses_overwrite_without_force(tmp_path: Path) -> None:
    root_dir = build_temp_project(tmp_path)
    run_pipeline(root_dir=root_dir, force=True)
    with pytest.raises(FileExistsError):
        run_publish(root_dir=root_dir, force=False)


def test_duckdb_repository_lookup_on_generated_output(tmp_path: Path) -> None:
    root_dir = build_temp_project(tmp_path)
    run_pipeline(root_dir=root_dir, force=True)
    repository = DuckDbSpatialRepository(root_dir)
    rows = repository.find_at_point(4.8365, 45.7483, "flood", "69")
    assert len(rows) == 2
    assert {row.mechanism_code for row in rows} == {"river_overflow", "surface_runoff"}


def test_repository_normalizes_nan_values_in_fallback_output(tmp_path: Path) -> None:
    repository = DuckDbSpatialRepository(tmp_path)
    output = repository._build_output(
        {
            "spatial_id": "demo-spatial-id",
            "geometry": None,
            "department_code": "69",
            "hazard_code": "flood",
            "mechanism_code": "river_overflow",
            "scenario_type": "current",
            "scenario_id": None,
            "applicable": True,
            "available": True,
            "coverage_status": "covered",
            "hazard_score": 80.0,
            "hazard_confidence_score": 75.0,
            "frequency_score": 100.0,
            "depth_score": 65.0,
            "dynamics_score": 60.0,
            "duration_score": 40.0,
            "return_period_years": 20.0,
            "depth_min_m": 0.4,
            "depth_max_m": 1.2,
            "velocity_class": "medium",
            "duration_class": "between_6h_and_24h",
            "water_type": "river",
            "source_class": "inondation forte",
            "source_name": "demo_data",
            "source_date": "2026-06-17",
            "source_resolution_m": 10.0,
            "native_resolution_m": 10.0,
            "effective_resolution_m": 10.0,
            "data_status": "simulee",
            "methodology_version": "FLOOD-MVP1-1.0.0",
            "data_version": "flood-demo-2026.06",
            "config_version": "flood-config-1.0.0",
            "created_at": datetime.now(UTC),
            "source_regulatory_zone": math.nan,
            "official_hazard_class": math.nan,
            "dominant_source": math.nan,
            "attributes": {"frequency_class": "frequent"},
        }
    )

    assert output.source_regulatory_zone is None
    assert output.official_hazard_class is None
    assert output.dominant_source is None
