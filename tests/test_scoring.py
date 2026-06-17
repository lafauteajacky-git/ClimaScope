from __future__ import annotations

from climate_monitor.models import (
    AssetCharacteristics,
    DataSourceMetadata,
    GeocodedAddress,
    HazardAssessment,
)
from climate_monitor.scoring import (
    ScoringEngine,
    classify_confidence_level,
    classify_risk_level,
    compute_confidence_score,
    normalize_score,
)


def build_hazard(
    hazard_id: str,
    applicable: bool = True,
    score: float | None = 50,
    status: str = "simulee",
) -> HazardAssessment:
    return HazardAssessment(
        hazard_id=hazard_id,
        hazard_name=hazard_id,
        description="demo",
        applicable=applicable,
        hazard_score=50 if applicable else None,
        exposure_score=50 if applicable else None,
        vulnerability_score=50 if applicable else None,
        adaptation_factor=1.0 if applicable else None,
        physical_risk_score=score if applicable else None,
        qualitative_level="modere" if applicable else "non concerne",
        explanation="demo",
        confidence_score=70,
        confidence_level="eleve" if applicable else "moyen",
        data_status=status,
        availability="disponible",
        period_reference="reference 2024",
        geographic_resolution="demo",
        source_metadata=DataSourceMetadata(
            provider="demo",
            source_name="demo",
            reference_date="2024",
            resolution="demo",
            data_status=status,
            availability="disponible",
            confidence_level="moyen",
            comment="demo",
        ),
        methodological_comment="demo",
    )


def test_normalize_score_between_0_and_100() -> None:
    assert normalize_score(120) == 100.0
    assert normalize_score(-5) == 0.0
    assert normalize_score(50) == 50.0


def test_risk_classification() -> None:
    assert classify_risk_level(18) == "faible"
    assert classify_risk_level(35) == "modere"
    assert classify_risk_level(58) == "significatif"
    assert classify_risk_level(76) == "eleve"
    assert classify_risk_level(92) == "tres eleve"


def test_confidence_classification() -> None:
    assert classify_confidence_level(35) == "faible"
    assert classify_confidence_level(60) == "moyen"
    assert classify_confidence_level(88) == "eleve"


def test_compute_hazard_score() -> None:
    engine = ScoringEngine()
    assert engine.compute_hazard_score(80, 70, 50, 1.0) == 28.0


def test_compute_global_score_with_weight_renormalization() -> None:
    engine = ScoringEngine()
    hazards = [
        build_hazard("flood", score=80),
        build_hazard("extreme_heat", score=40),
        build_hazard("coastal_flooding", applicable=False),
    ]
    score, level = engine.compute_global_score(
        hazards,
        {"flood": 0.5, "extreme_heat": 0.25, "coastal_flooding": 0.25},
    )
    assert score == 66.7
    assert level == "eleve"


def test_non_applicable_hazard_excluded() -> None:
    engine = ScoringEngine()
    hazards = [build_hazard("coastal_flooding", applicable=False)]
    score, level = engine.compute_global_score(hazards, {"coastal_flooding": 1.0})
    assert score == 0.0
    assert level == "faible"


def test_missing_data_in_confidence_score() -> None:
    geocoded = GeocodedAddress(
        normalized_address="demo",
        latitude=48.0,
        longitude=2.0,
        precision="demo",
        provider="demo",
        confidence_score=75,
    )
    hazards = [build_hazard("flood", score=60), build_hazard("heat", score=50, status="simulee")]
    score, level, drivers = compute_confidence_score(geocoded, hazards, AssetCharacteristics())
    assert score < 75
    assert level in {"moyen", "eleve"}
    assert "informations de vulnerabilite partielles" in drivers


def test_pydantic_model_validation() -> None:
    model = AssetCharacteristics(construction_year=1999, floor_count=4, basement_present=True)
    assert model.construction_year == 1999
    assert model.basement_present is True

