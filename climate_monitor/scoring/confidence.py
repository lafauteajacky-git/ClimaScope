from __future__ import annotations

from climate_monitor.models import AssetCharacteristics, GeocodedAddress, HazardAssessment

from .rules import classify_confidence_level


def compute_confidence_score(
    geocoded_address: GeocodedAddress,
    hazard_assessments: list[HazardAssessment],
    asset: AssetCharacteristics | None = None,
) -> tuple[float, str, list[str]]:
    hazard_count = len(hazard_assessments) or 1
    available_count = sum(
        1 for hazard in hazard_assessments if hazard.availability != "indisponible"
    )
    availability_component = (available_count / hazard_count) * 100

    resolution_map = {
        "batiment": 95,
        "parcelle": 90,
        "adresse": 85,
        "street": 78,
        "commune": 60,
        "municipality": 60,
        "demo": 75,
    }
    resolution_component = resolution_map.get(geocoded_address.precision, 60)

    status_scores = {"reelle": 90, "estimee": 70, "simulee": 55}
    status_component = sum(status_scores[h.data_status] for h in hazard_assessments) / hazard_count

    recency_component = 75
    vulnerability_fields = [
        asset.asset_type if asset else None,
        asset.usage if asset else None,
        asset.construction_year if asset else None,
        asset.basement_present if asset else None,
        asset.floor_count if asset else None,
        asset.flood_protection if asset else None,
        asset.cooling_system if asset else None,
    ]
    filled_vulnerability = sum(value is not None for value in vulnerability_fields)
    vulnerability_component = (filled_vulnerability / len(vulnerability_fields)) * 100
    hazard_coverage_component = (
        sum(1 for hazard in hazard_assessments if hazard.applicable) / hazard_count
    ) * 100
    geocoding_component = geocoded_address.confidence_score

    score = round(
        geocoding_component * 0.20
        + availability_component * 0.20
        + resolution_component * 0.15
        + recency_component * 0.15
        + status_component * 0.10
        + vulnerability_component * 0.10
        + hazard_coverage_component * 0.10,
        1,
    )

    drivers: list[str] = []
    if geocoding_component < 80:
        drivers.append("precision de geocodage imparfaite")
    if vulnerability_component < 60:
        drivers.append("informations de vulnerabilite partielles")
    if status_component < 70:
        drivers.append("presence de donnees simulees")
    if availability_component < 100:
        drivers.append("certaines donnees sont seulement partiellement disponibles")

    return score, classify_confidence_level(score), drivers
