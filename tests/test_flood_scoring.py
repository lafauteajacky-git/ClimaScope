from __future__ import annotations

from pathlib import Path

import pytest

from climate_monitor.application import (
    FloodConfidenceService,
    FloodScoringService,
    FloodVulnerabilityService,
)
from climate_monitor.domain import FloodHazardIntensity, FloodMechanismAssessment
from climate_monitor.models import AssetCharacteristics
from climate_monitor.services.config import load_yaml

ROOT_DIR = Path(__file__).resolve().parents[1]


def build_scoring_service() -> FloodScoringService:
    return FloodScoringService(load_yaml(ROOT_DIR / "config" / "flood_scoring.yml"))


def build_intensity(**overrides) -> FloodHazardIntensity:
    payload = {
        "mechanism_code": "river_overflow",
        "return_period_years": 20,
        "frequency_class": "frequent",
        "depth_min_m": 0.8,
        "depth_max_m": 1.3,
        "velocity_class": "medium",
        "duration_class": "between_1d_and_3d",
        "water_type": "river",
        "source_hazard_class": "fort",
        "source_regulatory_zone": "demo",
        "source_name": "demo_data",
        "source_date": "2026-06-17",
        "source_resolution_m": 10,
        "native_crs": "EPSG:4326",
        "data_status": "simulee",
        "coverage_status": "covered",
    }
    payload.update(overrides)
    return FloodHazardIntensity(**payload)


def test_frequency_depth_dynamics_duration_mapping() -> None:
    assessment = build_scoring_service().score_intensity(build_intensity())
    assert assessment.frequency_score == 100
    assert assessment.depth_score == 85
    assert assessment.dynamics_score == 60
    assert assessment.duration_score == 70
    assert assessment.hazard_score is not None


def test_component_weight_renormalization_with_missing_duration() -> None:
    assessment = build_scoring_service().score_intensity(build_intensity(duration_class=None))
    assert assessment.available is True
    assert "duration" in assessment.missing_components
    assert assessment.calculation_details["renormalized"] is True


def test_minimum_available_weight_threshold_makes_score_unavailable() -> None:
    assessment = build_scoring_service().score_intensity(
        build_intensity(
            return_period_years=None,
            frequency_class=None,
            velocity_class=None,
            duration_class=None,
        )
    )
    assert assessment.available is False
    assert assessment.hazard_score is None


def test_aggregate_uses_maximum_and_detects_multi_mechanism() -> None:
    service = build_scoring_service()
    hazard = service.aggregate(
        [
            FloodMechanismAssessment(
                mechanism_code="river_overflow",
                applicable=True,
                available=True,
                frequency_score=100,
                depth_score=85,
                dynamics_score=60,
                duration_score=70,
                available_component_weight=1.0,
                hazard_score=87,
                confidence_score=80,
                source_metadata={"source_name": "demo"},
            ),
            FloodMechanismAssessment(
                mechanism_code="surface_runoff",
                applicable=True,
                available=True,
                frequency_score=65,
                depth_score=65,
                dynamics_score=60,
                duration_score=40,
                available_component_weight=1.0,
                hazard_score=63,
                confidence_score=76,
                source_metadata={"source_name": "demo"},
            ),
            FloodMechanismAssessment(
                mechanism_code="groundwater_rise",
                applicable=True,
                available=True,
                frequency_score=65,
                depth_score=20,
                dynamics_score=25,
                duration_score=100,
                available_component_weight=1.0,
                hazard_score=46,
                confidence_score=74,
                source_metadata={"source_name": "demo"},
            ),
        ],
        data_version="demo",
    )
    assert hazard.flood_hazard_score == 87
    assert hazard.dominant_mechanism == "river_overflow"
    assert hazard.significant_mechanism_count == 3
    assert hazard.multi_mechanism_exposure is True


def test_vulnerability_multiplier_and_bounds() -> None:
    service = FloodVulnerabilityService(load_yaml(ROOT_DIR / "config" / "flood_vulnerability.yml"))
    profile = service.build_profile(
        AssetCharacteristics(
            basement_present=True,
            flood_protection=True,
            floor_count=3,
            usage="industriel",
        )
    )
    multiplier, details = service.compute_multiplier(profile)
    assert 0.75 <= multiplier <= 1.25
    assert details["final_multiplier"] == multiplier


def test_flood_confidence_is_separate_from_risk_score() -> None:
    scoring_service = build_scoring_service()
    confidence_service = FloodConfidenceService(load_yaml(ROOT_DIR / "config" / "confidence.yml"))
    hazard = scoring_service.aggregate([scoring_service.score_intensity(build_intensity())], "demo")
    hazard_confidence = confidence_service.compute_hazard_confidence(hazard)
    profile = FloodVulnerabilityService(
        load_yaml(ROOT_DIR / "config" / "flood_vulnerability.yml")
    ).build_profile(AssetCharacteristics())
    risk_confidence = confidence_service.compute_risk_confidence(hazard_confidence, profile)
    assert 0 <= hazard_confidence <= 100
    assert 0 <= risk_confidence <= 100
    assert risk_confidence != (hazard.flood_hazard_score or 0)


def test_flood_domain_validation() -> None:
    with pytest.raises(ValueError):
        build_intensity(depth_max_m=-1)
