from __future__ import annotations

import json
from datetime import date
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

from climate_monitor.models import (
    AssetCharacteristics,
    DataSourceMetadata,
    GeocodedAddress,
    HazardAssessment,
    PhysicalRiskAssessment,
)
from climate_monitor.scoring import ScoringEngine, classify_risk_level
from climate_monitor.scoring.confidence import compute_confidence_score
from climate_monitor.services.banking import build_banking_impacts


class DemoAssessmentProvider:
    def __init__(self, demo_data_path: str | Path, hazard_weights: dict[str, float]):
        self.demo_data_path = Path(demo_data_path)
        self.hazard_weights = hazard_weights
        self.engine = ScoringEngine()
        self._cases = self._load_cases()

    def _load_cases(self) -> dict[str, dict]:
        payload = json.loads(self.demo_data_path.read_text(encoding="utf-8"))
        return {case["normalized_address"].lower(): case for case in payload}

    def list_demo_cases(self) -> list[dict]:
        return list(self._cases.values())

    def find_case(self, normalized_address: str) -> dict | None:
        return self._cases.get(normalized_address.lower())

    def find_nearest_case(self, latitude: float, longitude: float) -> dict:
        return min(
            self._cases.values(),
            key=lambda case: self._distance_km(
                latitude,
                longitude,
                case["latitude"],
                case["longitude"],
            ),
        )

    def assess(
        self,
        geocoded_address: GeocodedAddress,
        asset: AssetCharacteristics | None = None,
    ) -> PhysicalRiskAssessment:
        case = self.find_case(geocoded_address.normalized_address)
        if case is None:
            raise ValueError("No local demonstration case matches this address.")
        return self.assess_from_case(case, geocoded_address, asset)

    def assess_from_case(
        self,
        case: dict,
        geocoded_address: GeocodedAddress,
        asset: AssetCharacteristics | None = None,
        hazard_overrides: dict[str, HazardAssessment] | None = None,
        summary_status: str | None = None,
        additional_missing_data: list[str] | None = None,
    ) -> PhysicalRiskAssessment:
        overrides = hazard_overrides or {}
        additional_missing_data = additional_missing_data or []

        hazard_assessments: list[HazardAssessment] = []
        for hazard_id, payload in case["hazards"].items():
            if hazard_id in overrides:
                hazard_assessments.append(overrides[hazard_id])
                continue
            vulnerability_score = self._adjust_vulnerability(
                payload["vulnerability_score"], hazard_id, asset
            )
            missing_inputs = self._collect_missing_inputs(asset)
            if not payload["applicable"]:
                physical_risk_score = None
                qualitative_level = "non concerne"
            else:
                physical_risk_score = self.engine.compute_hazard_score(
                    hazard_score=payload["hazard_score"],
                    exposure_score=payload["exposure_score"],
                    vulnerability_score=vulnerability_score,
                    adaptation_factor=payload["adaptation_factor"],
                )
                qualitative_level = classify_risk_level(physical_risk_score)

            hazard_assessments.append(
                HazardAssessment(
                    hazard_id=hazard_id,
                    hazard_name=payload["hazard_name"],
                    description=payload["description"],
                    applicable=payload["applicable"],
                    hazard_score=payload["hazard_score"],
                    exposure_score=payload["exposure_score"],
                    vulnerability_score=vulnerability_score if payload["applicable"] else None,
                    adaptation_factor=payload["adaptation_factor"],
                    physical_risk_score=physical_risk_score,
                    qualitative_level=qualitative_level,
                    explanation=payload["explanation"],
                    confidence_score=payload["confidence_score"],
                    confidence_level=payload["confidence_level"],
                    data_status=payload["data_status"],
                    availability=payload["availability"],
                    period_reference=payload["period_reference"],
                    geographic_resolution=payload["geographic_resolution"],
                    source_metadata=DataSourceMetadata(
                        provider="Climate Exposure Monitor",
                        source_name="Jeu local de demonstration",
                        reference_date=payload["period_reference"],
                        resolution=payload["geographic_resolution"],
                        data_status=payload["data_status"],
                        availability=payload["availability"],
                        confidence_level=payload["confidence_level"],
                        comment=payload["methodological_comment"],
                    ),
                    methodological_comment=payload["methodological_comment"],
                    missing_inputs=missing_inputs,
                )
            )

        global_score, global_level = self.engine.compute_global_score(
            hazard_assessments, self.hazard_weights
        )
        confidence_score, confidence_level, confidence_drivers = compute_confidence_score(
            geocoded_address, hazard_assessments, asset
        )

        top_factors = list(case["top_risk_factors"])
        top_factors.extend(confidence_drivers)

        missing_data = sorted(set(
            case["missing_data"]
            + self._collect_missing_inputs(asset)
            + additional_missing_data
        ))

        banking_impacts = list(case["banking_impacts"])
        for impact in build_banking_impacts(hazard_assessments):
            if impact not in banking_impacts:
                banking_impacts.append(impact)

        data_status_counts = {
            "reelle": sum(1 for hazard in hazard_assessments if hazard.data_status == "reelle"),
            "estimee": sum(1 for hazard in hazard_assessments if hazard.data_status == "estimee"),
            "simulee": sum(1 for hazard in hazard_assessments if hazard.data_status == "simulee"),
            "indisponible": sum(
                1 for hazard in hazard_assessments if hazard.availability == "indisponible"
            ),
        }

        return PhysicalRiskAssessment(
            address=geocoded_address,
            hazard_assessments=hazard_assessments,
            global_score=global_score,
            global_level=global_level,
            confidence_score=confidence_score,
            confidence_level=confidence_level,
            top_risk_factors=top_factors[:6],
            missing_data=missing_data,
            banking_impacts=banking_impacts[:6],
            analysis_date=date.today(),
            data_status_summary=summary_status or case["summary_status"],
            methodology_note=(
                "Score physique = alea x exposition x vulnerabilite x adaptation, puis "
                "agregation ponderee renormalisee sur les aleas applicables."
            ),
            data_status_counts=data_status_counts,
        )

    def _adjust_vulnerability(
        self,
        base_score: float | None,
        hazard_id: str,
        asset: AssetCharacteristics | None,
    ) -> float:
        if base_score is None:
            return 50.0
        if asset is None:
            return base_score

        adjusted = base_score
        if asset.basement_present and hazard_id in {"flood", "coastal_flooding"}:
            adjusted += 10
        if asset.flood_protection and hazard_id in {"flood", "coastal_flooding"}:
            adjusted -= 8
        if asset.cooling_system and hazard_id == "extreme_heat":
            adjusted -= 8
        if (
            asset.floor_count
            and asset.floor_count >= 5
            and hazard_id in {"flood", "coastal_flooding"}
        ):
            adjusted -= 4
        if asset.construction_year and asset.construction_year < 1980:
            adjusted += 5
        return max(5, min(round(adjusted, 1), 95))

    def _collect_missing_inputs(self, asset: AssetCharacteristics | None) -> list[str]:
        if asset is None:
            return [
                "type d'actif",
                "usage",
                "annee de construction",
                "presence d'un sous-sol",
                "nombre d'etages",
                "mesures anti-inondation",
                "systeme de refroidissement",
            ]
        missing = []
        mapping = {
            "type d'actif": asset.asset_type,
            "usage": asset.usage,
            "annee de construction": asset.construction_year,
            "presence d'un sous-sol": asset.basement_present,
            "nombre d'etages": asset.floor_count,
            "mesures anti-inondation": asset.flood_protection,
            "systeme de refroidissement": asset.cooling_system,
        }
        for label, value in mapping.items():
            if value is None:
                missing.append(label)
        return missing

    def get_vulnerability_score(
        self,
        case: dict,
        hazard_id: str,
        asset: AssetCharacteristics | None,
    ) -> float:
        payload = case["hazards"][hazard_id]
        return self._adjust_vulnerability(payload["vulnerability_score"], hazard_id, asset)

    @staticmethod
    def _distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        radius_km = 6371.0
        d_lat = radians(lat2 - lat1)
        d_lon = radians(lon2 - lon1)
        lat1_r = radians(lat1)
        lat2_r = radians(lat2)
        value = (
            sin(d_lat / 2) ** 2
            + cos(lat1_r) * cos(lat2_r) * sin(d_lon / 2) ** 2
        )
        return 2 * radius_km * asin(sqrt(value))
