from __future__ import annotations

import shutil
from pathlib import Path

from climate_monitor.infrastructure.repositories.spatial_hazard_repository import (
    SpatialHazardRepositoryError,
)
from climate_monitor.models import AssetCharacteristics, GeocodedAddress
from climate_monitor.pipelines.flood.run import run_pipeline
from climate_monitor.providers.hazards import FloodSpatialHazardProvider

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
    run_pipeline(root_dir=tmp_path, force=True)
    return tmp_path


def build_address(**overrides) -> GeocodedAddress:
    payload = {
        "normalized_address": "20 Quai Claude Bernard, 69007 Lyon, France",
        "latitude": 45.7483,
        "longitude": 4.8365,
        "precision": "adresse",
        "provider": "demo",
        "confidence_score": 90,
        "department_code": "69",
        "provider_kind": "demo",
    }
    payload.update(overrides)
    return GeocodedAddress(**payload)


def test_flood_provider_returns_dominant_mechanism_and_multiplier(tmp_path: Path) -> None:
    root_dir = build_temp_project(tmp_path)
    provider = FloodSpatialHazardProvider(root_dir)
    hazard, detail = provider.assess(
        build_address(),
        AssetCharacteristics(basement_present=True, flood_protection=True, floor_count=3),
    )
    assert hazard.hazard_id == "flood"
    assert hazard.details is not None
    assert hazard.details["dominant_mechanism"] == "river_overflow"
    assert detail is not None
    assert 0.75 <= detail.vulnerability_multiplier <= 1.25


def test_flood_provider_handles_absence_of_coverage(tmp_path: Path) -> None:
    root_dir = build_temp_project(tmp_path)
    provider = FloodSpatialHazardProvider(root_dir)
    hazard, detail = provider.assess(
        build_address(
            latitude=49.0,
            longitude=3.0,
            department_code="02",
        ),
        AssetCharacteristics(),
    )
    assert hazard.availability == "disponible"
    assert hazard.data_status == "simulee"
    assert hazard.source_metadata.source_name == "Profil departemental Inondation de demonstration"
    assert detail is not None


def test_flood_provider_handles_repository_failure(tmp_path: Path, monkeypatch) -> None:
    root_dir = build_temp_project(tmp_path)
    provider = FloodSpatialHazardProvider(root_dir)

    def raise_lookup_error(_self, **_kwargs):
        raise SpatialHazardRepositoryError("duckdb spatial indisponible")

    monkeypatch.setattr(type(provider.repository), "find_at_point", raise_lookup_error)
    hazard, detail = provider.assess(build_address(), AssetCharacteristics())

    assert hazard.availability == "disponible"
    assert hazard.data_status == "simulee"
    assert detail is not None


def test_flood_provider_handles_calculation_failure(tmp_path: Path, monkeypatch) -> None:
    root_dir = build_temp_project(tmp_path)
    provider = FloodSpatialHazardProvider(root_dir)

    def raise_calculation_error(_self, *_args, **_kwargs):
        raise RuntimeError("calcul flood impossible")

    monkeypatch.setattr(
        type(provider.lookup_service),
        "build_hazard_assessment",
        raise_calculation_error,
    )
    hazard, detail = provider.assess(build_address(), AssetCharacteristics())

    assert hazard.availability == "indisponible"
    assert "calcul flood impossible" in (hazard.data_unavailable_reason or "")
    assert detail is None


def test_flood_provider_extends_coverage_to_department_92(tmp_path: Path) -> None:
    root_dir = build_temp_project(tmp_path)
    provider = FloodSpatialHazardProvider(root_dir)
    hazard, detail = provider.assess(
        build_address(
            normalized_address="26 Rue Auber, 92120 Montrouge, France",
            latitude=48.8162,
            longitude=2.3137,
            department_code="92",
            city="Montrouge",
            postcode="92120",
            provider="IGN Geoplateforme",
            provider_kind="ign_geoplateforme",
        ),
        AssetCharacteristics(),
    )

    assert hazard.availability == "disponible"
    assert hazard.data_status == "simulee"
    assert hazard.details is not None
    assert hazard.details["coverage_model"] == "department_profile"
    assert detail is not None
