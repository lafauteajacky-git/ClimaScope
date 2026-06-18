from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from climate_monitor.application import (
    FloodConfidenceService,
    FloodScoringService,
    FloodSpatialLookupService,
    FloodVulnerabilityService,
)
from climate_monitor.domain import FloodPhysicalRiskAssessment
from climate_monitor.infrastructure.repositories import DuckDbSpatialRepository
from climate_monitor.infrastructure.repositories.spatial_hazard_repository import (
    SpatialHazardRepositoryError,
)
from climate_monitor.models import (
    AssetCharacteristics,
    DataSourceMetadata,
    GeocodedAddress,
    HazardAssessment,
)
from climate_monitor.scoring import classify_confidence_level, classify_risk_level
from climate_monitor.services.config import load_yaml


@dataclass(slots=True)
class FloodSpatialHazardProvider:
    root_dir: Path
    flood_scoring_config: dict = field(init=False)
    flood_vulnerability_config: dict = field(init=False)
    flood_confidence_config: dict = field(init=False)
    repository: DuckDbSpatialRepository = field(init=False)
    scoring_service: FloodScoringService = field(init=False)
    lookup_service: FloodSpatialLookupService = field(init=False)
    vulnerability_service: FloodVulnerabilityService = field(init=False)
    confidence_service: FloodConfidenceService = field(init=False)

    def __post_init__(self) -> None:
        self.flood_scoring_config = load_yaml(self.root_dir / "config" / "flood_scoring.yml")
        self.flood_vulnerability_config = load_yaml(
            self.root_dir / "config" / "flood_vulnerability.yml"
        )
        self.flood_confidence_config = load_yaml(self.root_dir / "config" / "confidence.yml")
        self.repository = DuckDbSpatialRepository(self.root_dir)
        self.scoring_service = FloodScoringService(self.flood_scoring_config)
        self.lookup_service = FloodSpatialLookupService(self.scoring_service)
        self.vulnerability_service = FloodVulnerabilityService(self.flood_vulnerability_config)
        self.confidence_service = FloodConfidenceService(self.flood_confidence_config)

    def assess(
        self,
        geocoded_address: GeocodedAddress,
        asset: AssetCharacteristics | None = None,
    ) -> tuple[HazardAssessment, FloodPhysicalRiskAssessment | None]:
        try:
            outputs = self.repository.find_at_point(
                longitude=geocoded_address.longitude,
                latitude=geocoded_address.latitude,
                hazard_code="flood",
                department_code=geocoded_address.department_code,
            )
        except SpatialHazardRepositoryError as exc:
            unavailable = HazardAssessment(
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
                explanation="Le lookup spatial Inondation local est temporairement indisponible.",
                confidence_score=28,
                confidence_level="faible",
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
                    comment=(
                        "Le moteur spatial local n'a pas pu interroger la base "
                        "Inondation dans cet environnement."
                    ),
                ),
                methodological_comment=(
                    "L'indisponibilite technique du moteur spatial n'est pas "
                    "interpretee comme un risque faible."
                ),
                data_unavailable_reason=str(exc),
            )
            return unavailable, None
        except Exception as exc:
            unavailable = HazardAssessment(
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
                explanation="Le lookup spatial Inondation local est temporairement indisponible.",
                confidence_score=28,
                confidence_level="faible",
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
                    comment=(
                        "Le moteur spatial local n'a pas pu interroger la base "
                        "Inondation dans cet environnement."
                    ),
                ),
                methodological_comment=(
                    "L'indisponibilite technique du moteur spatial n'est pas "
                    "interpretee comme un risque faible."
                ),
                data_unavailable_reason=f"erreur technique du provider Inondation: {exc}",
            )
            return unavailable, None
        if not outputs:
            unavailable = HazardAssessment(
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
                explanation="Aucune zone Inondation pre-calculee ne couvre ce point.",
                confidence_score=32,
                confidence_level="faible",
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
                    comment="Absence de couverture dans la base spatiale locale.",
                ),
                methodological_comment=(
                    "Le score d'alea Inondation est pre-calcule hors Streamlit. "
                    "L'absence de couverture n'est pas interpretee comme un risque faible."
                ),
                data_unavailable_reason="aucune couverture Inondation locale",
            )
            return unavailable, None

        data_version = outputs[0].data_version
        hazard_assessment = self.lookup_service.build_hazard_assessment(outputs, data_version)
        profile = self.vulnerability_service.build_profile(asset)
        multiplier, multiplier_details = self.vulnerability_service.compute_multiplier(profile)
        hazard_confidence = self.confidence_service.compute_hazard_confidence(hazard_assessment)
        risk_confidence = self.confidence_service.compute_risk_confidence(
            hazard_confidence,
            profile,
        )
        physical_score = self.vulnerability_service.compute_physical_score(
            hazard_assessment.flood_hazard_score,
            multiplier,
        )

        key_drivers = []
        mitigating_factors = []
        if profile.basement_present:
            key_drivers.append("presence d'un sous-sol")
        if hazard_assessment.multi_mechanism_exposure:
            key_drivers.append("exposition multi-mecanismes")
        if profile.flood_barriers_present:
            mitigating_factors.append("mesures anti-inondation renseignees")
        if profile.refuge_floor_available:
            mitigating_factors.append("presence d'un etage refuge")

        flood_physical = FloodPhysicalRiskAssessment(
            hazard_assessment=hazard_assessment,
            vulnerability_profile=profile,
            vulnerability_multiplier=multiplier,
            physical_risk_score=physical_score,
            qualitative_level=(
                classify_risk_level(physical_score)
                if physical_score is not None
                else "indisponible"
            ),
            risk_confidence_score=risk_confidence,
            key_drivers=key_drivers,
            mitigating_factors=mitigating_factors,
            due_diligence_recommendations=[
                "Verifier les niveaux bas, les equipements critiques et les mesures de protection.",
                "Confirmer la source du mecanisme dominant et les composantes manquantes.",
            ],
            limitations=[
                "Le score interne ne constitue pas une classe reglementaire.",
                "Aucune fonction de dommage n'est appliquee.",
                "Aucun scenario climatique futur n'est inclus.",
            ],
        )

        dominant_output = max(outputs, key=lambda item: item.hazard_score or 0.0)
        resolution_value = (
            dominant_output.effective_resolution_m or dominant_output.source_resolution_m
        )
        detail_payload = {
            "flood_hazard_score": hazard_assessment.flood_hazard_score,
            "dominant_mechanism": hazard_assessment.dominant_mechanism,
            "significant_mechanism_count": hazard_assessment.significant_mechanism_count,
            "multi_mechanism_exposure": hazard_assessment.multi_mechanism_exposure,
            "hazard_confidence_score": hazard_confidence,
            "risk_confidence_score": risk_confidence,
            "vulnerability_multiplier": multiplier,
            "vulnerability_details": multiplier_details,
            "mechanisms": {
                output.mechanism_code or "unknown": {
                    "hazard_score": output.hazard_score,
                    "frequency_score": output.frequency_score,
                    "depth_score": output.depth_score,
                    "dynamics_score": output.dynamics_score,
                    "duration_score": output.duration_score,
                    "return_period_years": output.return_period_years,
                    "depth_min_m": output.depth_min_m,
                    "depth_max_m": output.depth_max_m,
                    "velocity_class": output.velocity_class,
                    "duration_class": output.duration_class,
                    "source_name": output.source_name,
                    "source_class": output.source_class,
                    "coverage_status": output.coverage_status,
                    "confidence_score": output.hazard_confidence_score,
                }
                for output in outputs
            },
            "recommendations": flood_physical.due_diligence_recommendations,
            "limitations": flood_physical.limitations,
        }

        hazard = HazardAssessment(
            hazard_id="flood",
            hazard_name="Inondation",
            description="Score composite Inondation pre-calcule hors Streamlit.",
            applicable=True,
            hazard_score=hazard_assessment.flood_hazard_score,
            exposure_score=hazard_assessment.flood_hazard_score,
            vulnerability_score=round((multiplier / 1.25) * 100, 1),
            adaptation_factor=1.0,
            physical_risk_score=physical_score,
            qualitative_level=flood_physical.qualitative_level,
            explanation=(
                "Alea pre-calcule dominant: "
                f"{hazard_assessment.dominant_mechanism or 'indisponible'}. "
                f"Score d'alea {hazard_assessment.flood_hazard_score or 'indisponible'} "
                f"x multiplicateur {multiplier} = {physical_score or 'indisponible'}."
            ),
            confidence_score=risk_confidence,
            confidence_level=classify_confidence_level(risk_confidence),
            data_status=dominant_output.data_status,
            availability="disponible",
            period_reference=dominant_output.source_date,
            geographic_resolution="base spatiale GeoParquet partitionnee",
            source_metadata=DataSourceMetadata(
                provider="Climate Exposure Monitor",
                source_name=dominant_output.source_name,
                reference_date=dominant_output.source_date,
                resolution=f"{resolution_value} m",
                data_status=dominant_output.data_status,
                availability="disponible",
                confidence_level=classify_confidence_level(hazard_confidence),
                comment=(
                    "Score d'alea Inondation pre-calcule dans un pipeline local puis "
                    "interroge via DuckDB Spatial."
                ),
            ),
            methodological_comment=(
                "Le score d'alea Inondation est pre-calcule par mecanisme. "
                "Le score final retient le mecanisme dominant, puis applique un "
                "multiplicateur simple de vulnerabilite."
            ),
            source_exposure_class=dominant_output.source_class,
            source_exposure_label=dominant_output.official_hazard_class,
            source_exposure_reference=dominant_output.source_regulatory_zone,
            map_geometry=dominant_output.geometry,
            details=detail_payload,
        )
        return hazard, flood_physical
