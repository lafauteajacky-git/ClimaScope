from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from climate_monitor.models import (
    AddressInput,
    AssetCharacteristics,
    DataSourceMetadata,
    HazardAssessment,
    PhysicalRiskAssessment,
)
from climate_monitor.scoring import classify_confidence_level

from .config import load_yaml
from .settings import Settings


@dataclass(slots=True)
class AssessmentService:
    root_dir: Path
    hazard_weights: dict[str, float] = field(init=False)
    scoring_config: dict = field(init=False)
    demo_data_path: Path = field(init=False)
    settings: Settings = field(init=False)
    geocode_cache: dict[tuple[str, str], object | None] = field(init=False, default_factory=dict)
    demo_geocoder: Any = field(init=False, default=None)
    real_geocoder: Any = field(init=False, default=None)
    assessment_provider: Any = field(init=False, default=None)
    flood_provider: Any = field(init=False, default=None)
    rga_provider: Any = field(init=False, default=None)

    def __post_init__(self) -> None:
        self.scoring_config = load_yaml(self.root_dir / "config" / "scoring.yml")
        self.hazard_weights = self.scoring_config["hazard_weights"]
        self.demo_data_path = self.root_dir / "data" / "demo" / "demo_cases.json"
        self.settings = Settings.from_env(self.root_dir)

    def list_demo_addresses(self) -> list[str]:
        provider = self._get_assessment_provider()
        return [case["display_name"] for case in provider.list_demo_cases()]

    def geocode(self, address: str, mode: str) -> tuple[bool, str, object | None]:
        try:
            result = self._geocode_cached(address, mode)
        except self._get_geocoding_error_type() as exc:
            return False, str(exc), None
        if result is None:
            if mode == "real":
                if not self.settings.enable_real_geocoding or self._get_real_geocoder() is None:
                    return False, "Le geocodage reel IGN est desactive dans la configuration.", None
                return (
                    False,
                    "Aucune adresse n'a ete trouvee par le service de geocodage IGN.",
                    None,
                )
            return (
                False,
                "Adresse introuvable. En mode demonstration, selectionnez une adresse prechargee. "
                "En mode reel, saisissez une adresse geocodee via IGN.",
                None,
            )
        if mode == "real" and not self._is_in_metropolitan_france(
            result.latitude,
            result.longitude,
        ):
            return (
                False,
                "L'adresse geocodee se situe hors France metropolitaine, hors perimetre du MVP1.",
                None,
            )
        return True, "Adresse localisee avec succes.", result

    def assess(
        self,
        address: str,
        mode: str,
        asset: AssetCharacteristics | None = None,
    ) -> PhysicalRiskAssessment:
        ok, message, geocoded = self.geocode(address, mode)
        if not ok or geocoded is None:
            raise ValueError(message)
        try:
            if mode == "demo":
                base_assessment = self._get_assessment_provider().assess(geocoded, asset)
                return self._apply_flood_override(base_assessment, geocoded, asset, mode="demo")
            return self._assess_real_mode(geocoded, asset)
        except Exception as exc:
            return self._build_fallback_assessment(
                geocoded_address=geocoded,
                asset=asset,
                mode=mode,
                technical_reason=str(exc),
            )

    def _geocode_cached(self, address: str, mode: str):
        cache_key = (address.strip().lower(), mode)
        if cache_key in self.geocode_cache:
            return self.geocode_cache[cache_key]
        address_input = AddressInput(input_address=address, mode=mode)
        if mode == "demo":
            result = self._get_demo_geocoder().geocode(address_input)
            self.geocode_cache[cache_key] = result
            return result
        real_geocoder = self._get_real_geocoder()
        if real_geocoder is None:
            return None
        result = real_geocoder.geocode(address_input)
        self.geocode_cache[cache_key] = result
        return result

    def _assess_real_mode(
        self,
        geocoded_address,
        asset: AssetCharacteristics | None,
    ) -> PhysicalRiskAssessment:
        assessment_provider = self._get_assessment_provider()
        nearest_case = assessment_provider.find_nearest_case(
            geocoded_address.latitude,
            geocoded_address.longitude,
        )
        hazard_overrides = {}
        additional_missing_data: list[str] = []
        rga_provider = self._get_rga_provider()
        if rga_provider is None:
            hazard_overrides["clay_shrink_swell"] = self._build_unavailable_rga_assessment(
                "Donnee RGA locale non configuree pour le mode reel."
            )
            additional_missing_data.append("donnee RGA locale non configuree")
        else:
            vulnerability_score = assessment_provider.get_vulnerability_score(
                nearest_case,
                "clay_shrink_swell",
                asset,
            )
            try:
                hazard_overrides["clay_shrink_swell"] = rga_provider.assess(
                    geocoded_address=geocoded_address,
                    vulnerability_score=vulnerability_score,
                    adaptation_factor=1.0,
                )
            except Exception as exc:
                hazard_overrides["clay_shrink_swell"] = self._build_unavailable_rga_assessment(
                    f"Donnee RGA temporairement indisponible: {exc}"
                )
            if hazard_overrides["clay_shrink_swell"].availability == "indisponible":
                additional_missing_data.append(
                    hazard_overrides["clay_shrink_swell"].data_unavailable_reason
                    or "donnee RGA indisponible"
                )

        assessment = assessment_provider.assess_from_case(
            nearest_case,
            geocoded_address,
            asset,
            hazard_overrides=hazard_overrides,
            summary_status=self._build_hybrid_summary(hazard_overrides),
            additional_missing_data=additional_missing_data,
        )
        assessment = self._apply_flood_override(assessment, geocoded_address, asset, mode="real")
        assessment.methodology_note = (
            assessment.methodology_note
            + " En mode reel, le geocodage provient d'IGN Geoplateforme et le RGA "
            + "provient du zonage officiel Georisques 2026 lorsque la couche locale est disponible."
        )
        return assessment

    def _apply_flood_override(
        self,
        assessment: PhysicalRiskAssessment,
        geocoded_address,
        asset: AssetCharacteristics | None,
        mode: str,
    ) -> PhysicalRiskAssessment:
        flood_hazard, flood_detail = self._get_flood_provider().assess(geocoded_address, asset)
        updated_hazards = []
        for hazard in assessment.hazard_assessments:
            updated_hazards.append(flood_hazard if hazard.hazard_id == "flood" else hazard)

        global_score, global_level = self._get_assessment_provider().engine.compute_global_score(
            updated_hazards,
            self.hazard_weights,
        )
        assessment.hazard_assessments = updated_hazards
        assessment.global_score = global_score
        assessment.global_level = global_level
        assessment.data_status_counts = {
            "reelle": sum(1 for hazard in updated_hazards if hazard.data_status == "reelle"),
            "estimee": sum(1 for hazard in updated_hazards if hazard.data_status == "estimee"),
            "simulee": sum(1 for hazard in updated_hazards if hazard.data_status == "simulee"),
            "indisponible": sum(
                1 for hazard in updated_hazards if hazard.availability == "indisponible"
            ),
        }
        if flood_hazard.availability == "indisponible":
            missing_reason = (
                flood_hazard.data_unavailable_reason or "donnee Inondation indisponible"
            )
            assessment.missing_data = sorted(
                set(assessment.missing_data + [missing_reason])
            )
        if flood_detail is not None:
            if flood_detail.key_drivers:
                assessment.top_risk_factors = list(dict.fromkeys(
                    flood_detail.key_drivers + assessment.top_risk_factors
                ))[:6]
            if flood_detail.due_diligence_recommendations:
                assessment.banking_impacts = list(dict.fromkeys(
                    flood_detail.due_diligence_recommendations + assessment.banking_impacts
                ))[:6]
        if mode == "demo":
            assessment.data_status_summary = (
                "Analyse demo avec base spatiale Inondation simulee "
                "et autres aleas de demonstration."
            )
        return assessment

    def _build_fallback_assessment(
        self,
        geocoded_address,
        asset: AssetCharacteristics | None,
        mode: str,
        technical_reason: str,
    ) -> PhysicalRiskAssessment:
        assessment_provider = self._get_assessment_provider()
        if mode == "demo":
            base_assessment = assessment_provider.assess(geocoded_address, asset)
            return self._replace_hazard_and_refresh(
                base_assessment,
                self._build_unavailable_flood_assessment(
                    f"Module Inondation indisponible: {technical_reason}"
                ),
                additional_missing_data=[f"incident technique analyse: {technical_reason}"],
                status_suffix="Analyse demonstration avec incident technique sur un module.",
            )

        nearest_case = assessment_provider.find_nearest_case(
            geocoded_address.latitude,
            geocoded_address.longitude,
        )
        fallback_assessment = assessment_provider.assess_from_case(
            nearest_case,
            geocoded_address,
            asset,
            hazard_overrides={
                "clay_shrink_swell": self._build_unavailable_rga_assessment(
                    f"Donnee RGA temporairement indisponible: {technical_reason}"
                ),
                "flood": self._build_unavailable_flood_assessment(
                    f"Module Inondation indisponible: {technical_reason}"
                ),
            },
            summary_status=(
                "Analyse hybride degradee - certaines donnees reelles "
                "sont temporairement indisponibles dans cet environnement."
            ),
            additional_missing_data=[f"incident technique analyse: {technical_reason}"],
        )
        return fallback_assessment

    def _replace_hazard_and_refresh(
        self,
        assessment: PhysicalRiskAssessment,
        replacement_hazard: HazardAssessment,
        additional_missing_data: list[str],
        status_suffix: str,
    ) -> PhysicalRiskAssessment:
        updated_hazards = [
            replacement_hazard if hazard.hazard_id == replacement_hazard.hazard_id else hazard
            for hazard in assessment.hazard_assessments
        ]
        global_score, global_level = self._get_assessment_provider().engine.compute_global_score(
            updated_hazards,
            self.hazard_weights,
        )
        assessment.hazard_assessments = updated_hazards
        assessment.global_score = global_score
        assessment.global_level = global_level
        assessment.data_status_counts = {
            "reelle": sum(1 for hazard in updated_hazards if hazard.data_status == "reelle"),
            "estimee": sum(1 for hazard in updated_hazards if hazard.data_status == "estimee"),
            "simulee": sum(1 for hazard in updated_hazards if hazard.data_status == "simulee"),
            "indisponible": sum(
                1 for hazard in updated_hazards if hazard.availability == "indisponible"
            ),
        }
        assessment.missing_data = sorted(set(assessment.missing_data + additional_missing_data))
        assessment.data_status_summary = status_suffix
        return assessment

    def _get_assessment_provider(self):
        if self.assessment_provider is None:
            from climate_monitor.providers.demo import DemoAssessmentProvider

            self.assessment_provider = DemoAssessmentProvider(
                self.demo_data_path,
                self.hazard_weights,
            )
        return self.assessment_provider

    def _get_demo_geocoder(self):
        if self.demo_geocoder is None:
            from climate_monitor.providers.geocoding import DemoGeocodingProvider

            self.demo_geocoder = DemoGeocodingProvider(self.demo_data_path)
        return self.demo_geocoder

    def _get_real_geocoder(self):
        if self.real_geocoder is not None:
            return self.real_geocoder
        if not (
            self.settings.enable_real_geocoding
            and self.settings.geocoding_provider == "ign_geoplateforme"
        ):
            return None
        from climate_monitor.providers.geocoding import IgnGeoplateformeGeocodingProvider

        self.real_geocoder = IgnGeoplateformeGeocodingProvider(
            timeout_seconds=self.settings.geocoding_timeout_seconds,
            max_results=self.settings.geocoding_max_results,
            user_agent=self.settings.geocoding_user_agent,
        )
        return self.real_geocoder

    def _get_flood_provider(self):
        if self.flood_provider is None:
            from climate_monitor.providers.hazards import FloodSpatialHazardProvider

            self.flood_provider = FloodSpatialHazardProvider(self.root_dir)
        return self.flood_provider

    def _get_rga_provider(self):
        if self.rga_provider is not None:
            return self.rga_provider
        if not self.settings.enable_real_rga:
            return None
        from climate_monitor.providers.hazards import Rga2026Provider

        self.rga_provider = Rga2026Provider(
            data_path=self.settings.rga_processed_path,
            score_mapping=self.scoring_config["rga"]["source_classes"],
        )
        return self.rga_provider

    @staticmethod
    def _get_geocoding_error_type():
        from climate_monitor.providers.geocoding import GeocodingError

        return GeocodingError

    def _build_hybrid_summary(self, hazard_overrides: dict[str, object]) -> str:
        available_real_count = sum(
            1
            for hazard in hazard_overrides.values()
            if getattr(hazard, "data_status", None) == "reelle"
            and getattr(hazard, "availability", None) != "indisponible"
        )
        unavailable_count = sum(
            1
            for hazard in hazard_overrides.values()
            if getattr(hazard, "availability", None) == "indisponible"
        )
        simulated_count = len(self.hazard_weights) - len(hazard_overrides)
        return (
            f"Analyse hybride - {available_real_count} alea reel disponible sur 6 "
            f"({simulated_count} aleas encore simules, {unavailable_count} indisponible)."
        )

    def _build_unavailable_rga_assessment(self, reason: str) -> HazardAssessment:
        confidence_score = 35.0
        return HazardAssessment(
            hazard_id="clay_shrink_swell",
            hazard_name="Retrait-gonflement des argiles",
            description="Classe officielle d'exposition au retrait-gonflement des argiles.",
            applicable=True,
            hazard_score=None,
            exposure_score=None,
            vulnerability_score=None,
            adaptation_factor=None,
            physical_risk_score=None,
            qualitative_level="indisponible",
            explanation=reason,
            confidence_score=confidence_score,
            confidence_level=classify_confidence_level(confidence_score),
            data_status="reelle",
            availability="indisponible",
            period_reference="arrete du 9 janvier 2026",
            geographic_resolution="zonage polygonal officiel",
            source_metadata=DataSourceMetadata(
                provider="Georisques",
                source_name="Carte d'exposition au retrait-gonflement des argiles - version 2026",
                reference_date="2026-01-09",
                resolution="Zonage polygonal officiel",
                data_status="reelle",
                availability="indisponible",
                confidence_level="faible",
                url="https://www.georisques.gouv.fr/donnees/bases-de-donnees/retrait-gonflement-des-argiles-version-2026",
                comment="La couche locale RGA n'est pas disponible dans cet environnement.",
            ),
            methodological_comment=(
                "L'absence de couche RGA locale en mode reel n'est pas interpretee "
                "comme un risque faible."
            ),
            data_unavailable_reason=reason,
        )

    def _build_unavailable_flood_assessment(self, reason: str) -> HazardAssessment:
        confidence_score = 28.0
        return HazardAssessment(
            hazard_id="flood",
            hazard_name="Inondation",
            description="Score composite Inondation pre-calcule hors Streamlit.",
            applicable=True,
            hazard_score=None,
            exposure_score=None,
            vulnerability_score=None,
            adaptation_factor=None,
            physical_risk_score=None,
            qualitative_level="indisponible",
            explanation=(
                "Le module Inondation est temporairement indisponible "
                "dans cet environnement."
            ),
            confidence_score=confidence_score,
            confidence_level=classify_confidence_level(confidence_score),
            data_status="simulee",
            availability="indisponible",
            period_reference="jeu local de demonstration",
            geographic_resolution="partition GeoParquet locale",
            source_metadata=DataSourceMetadata(
                provider="Climate Exposure Monitor",
                source_name="Base spatiale Inondation locale",
                reference_date="2026-06-17",
                resolution="GeoParquet partitionne",
                data_status="simulee",
                availability="indisponible",
                confidence_level="faible",
                comment="Le module Inondation n'a pas pu produire un resultat fiable.",
            ),
            methodological_comment=(
                "L'indisponibilite technique du module Inondation n'est pas "
                "interpretee comme un risque faible."
            ),
            data_unavailable_reason=reason,
        )

    @staticmethod
    def _is_in_metropolitan_france(latitude: float, longitude: float) -> bool:
        return 41.0 <= latitude <= 51.5 and -5.5 <= longitude <= 9.8
