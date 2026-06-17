from __future__ import annotations

from pathlib import Path

from climate_monitor.models import AssetCharacteristics
from climate_monitor.providers.demo import DemoAssessmentProvider
from climate_monitor.providers.geocoding import DemoGeocodingProvider

ROOT_DIR = Path(__file__).resolve().parents[1]
DEMO_DATA_PATH = ROOT_DIR / "data" / "demo" / "demo_cases.json"


def test_demo_cases_are_coherent() -> None:
    weights = {
        "flood": 0.25,
        "clay_shrink_swell": 0.20,
        "extreme_heat": 0.20,
        "drought": 0.15,
        "wildfire": 0.10,
        "coastal_flooding": 0.10,
    }
    geocoder = DemoGeocodingProvider(DEMO_DATA_PATH)
    provider = DemoAssessmentProvider(DEMO_DATA_PATH, weights)

    for address in [case["display_name"] for case in provider.list_demo_cases()]:
        geocoded = geocoder.geocode(type("Input", (), {"input_address": address, "mode": "demo"})())
        assert geocoded is not None
        assessment = provider.assess(geocoded, AssetCharacteristics())
        assert len(assessment.hazard_assessments) == 6
        assert 0 <= assessment.global_score <= 100
        assert 0 <= assessment.confidence_score <= 100
        assert assessment.global_level
        assert assessment.confidence_level
