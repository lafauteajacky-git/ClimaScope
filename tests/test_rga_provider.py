from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import Polygon

from climate_monitor.models import GeocodedAddress
from climate_monitor.providers.hazards import Rga2026Provider

SCORE_MAPPING = {
    "faible": {"demo_score": 20, "official_label": "Exposition faible"},
    "moyen": {"demo_score": 55, "official_label": "Exposition moyenne"},
    "fort": {"demo_score": 85, "official_label": "Exposition forte"},
}


def write_layer(tmp_path: Path, source_class: str = "fort") -> Path:
    gdf = gpd.GeoDataFrame(
        [
            {
                "id_zone_rga": "rga-1",
                "source_exposure_class": source_class,
                "source_exposure_label": f"Exposition {source_class}",
            }
        ],
        geometry=[Polygon([(1.0, 43.0), (1.0, 44.0), (2.0, 44.0), (2.0, 43.0)])],
        crs="EPSG:4326",
    )
    path = tmp_path / "rga.parquet"
    gdf.to_parquet(path, index=False)
    return path


def build_address(city: str = "Toulouse", department_code: str = "31") -> GeocodedAddress:
    return GeocodedAddress(
        normalized_address="18 Route de Seysses, 31100 Toulouse",
        latitude=43.5826,
        longitude=1.4228,
        precision="adresse",
        provider="IGN",
        confidence_score=96,
        city=city,
        department_code=department_code,
        provider_kind="ign_geoplateforme",
    )


@pytest.mark.parametrize(
    ("source_class", "expected_label", "expected_score"),
    [
        ("faible", "Exposition faible", 20),
        ("moyen", "Exposition moyenne", 55),
        ("fort", "Exposition forte", 85),
    ],
)
def test_rga_provider_maps_source_class_to_demo_score(
    tmp_path: Path,
    source_class: str,
    expected_label: str,
    expected_score: int,
) -> None:
    provider = Rga2026Provider(write_layer(tmp_path, source_class), SCORE_MAPPING)
    hazard = provider.assess(build_address(), vulnerability_score=60)
    assert hazard.source_exposure_class == source_class
    assert hazard.source_exposure_label == expected_label
    assert hazard.hazard_score == expected_score
    assert hazard.exposure_score == expected_score
    assert hazard.data_status == "reelle"


def test_rga_provider_unknown_class_is_not_converted_to_low_risk(tmp_path: Path) -> None:
    provider = Rga2026Provider(write_layer(tmp_path, "mystere"), SCORE_MAPPING)
    hazard = provider.assess(build_address(), vulnerability_score=60)
    assert hazard.physical_risk_score is None
    assert hazard.availability == "partielle"
    assert "Classe officielle RGA inconnue" in (hazard.data_unavailable_reason or "")


def test_rga_provider_absence_of_coverage_is_not_low_risk(tmp_path: Path) -> None:
    provider = Rga2026Provider(write_layer(tmp_path, "fort"), SCORE_MAPPING)
    outside = build_address(city="Paris", department_code="75")
    outside.latitude = 48.8566
    outside.longitude = 2.3522
    hazard = provider.assess(outside, vulnerability_score=60)
    assert hazard.physical_risk_score is None
    assert hazard.availability == "indisponible"
    assert "non disponible" in hazard.explanation.lower()


def test_rga_provider_missing_file(tmp_path: Path) -> None:
    provider = Rga2026Provider(tmp_path / "missing.parquet", SCORE_MAPPING)
    hazard = provider.assess(build_address(), vulnerability_score=60)
    assert hazard.physical_risk_score is None
    assert hazard.availability == "indisponible"
