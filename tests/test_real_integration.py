from __future__ import annotations

from pathlib import Path

import geopandas as gpd
from shapely.geometry import Polygon

from climate_monitor.models import AssetCharacteristics, GeocodedAddress
from climate_monitor.providers.demo import DemoAssessmentProvider
from climate_monitor.providers.hazards import Rga2026Provider

ROOT_DIR = Path(__file__).resolve().parents[1]
DEMO_DATA_PATH = ROOT_DIR / "data" / "demo" / "demo_cases.json"


def test_local_integration_chain_for_real_rga(tmp_path: Path) -> None:
    gdf = gpd.GeoDataFrame(
        [
            {
                "id_zone_rga": "rga-086145",
                "source_exposure_class": "fort",
                "source_exposure_label": "Exposition forte",
            }
        ],
        geometry=[Polygon([(1.0, 43.0), (1.0, 44.0), (2.0, 44.0), (2.0, 43.0)])],
        crs="EPSG:4326",
    )
    parquet_path = tmp_path / "rga.parquet"
    gdf.to_parquet(parquet_path, index=False)

    geocoded = GeocodedAddress(
        normalized_address="18 Route de Seysses, 31100 Toulouse, France",
        latitude=43.5826,
        longitude=1.4228,
        precision="adresse",
        provider="IGN Geoplateforme",
        confidence_score=97,
        city="Toulouse",
        postcode="31100",
        department_code="31",
        provider_kind="ign_geoplateforme",
    )
    weights = {
        "flood": 0.25,
        "clay_shrink_swell": 0.20,
        "extreme_heat": 0.20,
        "drought": 0.15,
        "wildfire": 0.10,
        "coastal_flooding": 0.10,
    }
    demo_provider = DemoAssessmentProvider(DEMO_DATA_PATH, weights)
    nearest_case = demo_provider.find_nearest_case(geocoded.latitude, geocoded.longitude)
    vulnerability = demo_provider.get_vulnerability_score(
        nearest_case,
        "clay_shrink_swell",
        AssetCharacteristics(),
    )
    rga_provider = Rga2026Provider(
        parquet_path,
        {
            "faible": {"demo_score": 20, "official_label": "Exposition faible"},
            "moyen": {"demo_score": 55, "official_label": "Exposition moyenne"},
            "fort": {"demo_score": 85, "official_label": "Exposition forte"},
        },
    )
    rga_hazard = rga_provider.assess(geocoded, vulnerability_score=vulnerability)
    assessment = demo_provider.assess_from_case(
        nearest_case,
        geocoded,
        AssetCharacteristics(),
        hazard_overrides={"clay_shrink_swell": rga_hazard},
        summary_status="Analyse hybride - 1 alea reel sur 6.",
    )

    assert rga_hazard.source_exposure_label == "Exposition forte"
    assert len(assessment.hazard_assessments) == 6
    assert assessment.data_status_counts["reelle"] == 1
    assert 0 <= assessment.global_score <= 100
