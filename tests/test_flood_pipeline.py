from __future__ import annotations

import shutil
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
