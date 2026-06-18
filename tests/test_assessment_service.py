from __future__ import annotations

from pathlib import Path

from climate_monitor.models import AssetCharacteristics, GeocodedAddress
from climate_monitor.services.assessment import AssessmentService

ROOT_DIR = Path(__file__).resolve().parents[1]


class FailingFloodProvider:
    def assess(self, *_args, **_kwargs):
        raise RuntimeError("provider flood indisponible")


class FailingRgaProvider:
    def assess(self, *_args, **_kwargs):
        raise RuntimeError("provider rga indisponible")


def build_real_geocoded_address() -> GeocodedAddress:
    return GeocodedAddress(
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


def build_hauts_de_seine_address() -> GeocodedAddress:
    return GeocodedAddress(
        normalized_address="26 Rue Auber, 92120 Montrouge, France",
        latitude=48.8162,
        longitude=2.3137,
        precision="adresse",
        provider="IGN Geoplateforme",
        confidence_score=96,
        city="Montrouge",
        postcode="92120",
        department_code="92",
        provider_kind="ign_geoplateforme",
    )


def test_assessment_service_returns_degraded_demo_assessment_when_flood_fails(
    monkeypatch,
) -> None:
    service = AssessmentService(ROOT_DIR)
    monkeypatch.setattr(
        type(service),
        "_get_flood_provider",
        lambda self: FailingFloodProvider(),
    )

    assessment = service.assess(
        service.list_demo_addresses()[0],
        "demo",
        AssetCharacteristics(),
    )

    flood = next(hazard for hazard in assessment.hazard_assessments if hazard.hazard_id == "flood")
    assert flood.availability == "indisponible"
    assert "provider flood indisponible" in (flood.data_unavailable_reason or "")


def test_assessment_service_returns_unavailable_rga_when_real_rga_fails(
    monkeypatch,
) -> None:
    service = AssessmentService(ROOT_DIR)
    geocoded = build_real_geocoded_address()
    monkeypatch.setattr(
        type(service),
        "geocode",
        lambda self, address, mode: (True, "ok", geocoded),
    )
    monkeypatch.setattr(
        type(service),
        "_get_rga_provider",
        lambda self: FailingRgaProvider(),
    )

    assessment = service.assess(
        "18 Route de Seysses, 31100 Toulouse",
        "real",
        AssetCharacteristics(),
    )

    clay = next(
        hazard
        for hazard in assessment.hazard_assessments
        if hazard.hazard_id == "clay_shrink_swell"
    )
    assert clay.availability == "indisponible"
    assert "provider rga indisponible" in (clay.data_unavailable_reason or "")


def test_assessment_service_extends_flood_to_department_92(monkeypatch) -> None:
    service = AssessmentService(ROOT_DIR)
    geocoded = build_hauts_de_seine_address()
    monkeypatch.setattr(
        type(service),
        "geocode",
        lambda self, address, mode: (True, "ok", geocoded),
    )
    monkeypatch.setattr(
        type(service),
        "_get_rga_provider",
        lambda self: None,
    )

    assessment = service.assess(
        "26 Rue Auber, 92120 Montrouge",
        "real",
        AssetCharacteristics(),
    )

    flood = next(hazard for hazard in assessment.hazard_assessments if hazard.hazard_id == "flood")
    assert flood.availability == "disponible"
    assert flood.data_status == "simulee"
    assert flood.details is not None
    assert flood.details["coverage_model"] == "department_profile"
