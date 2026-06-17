from __future__ import annotations

from pathlib import Path

from climate_monitor.geospatial import (
    GeospatialError,
    extract_local_polygon_geojson,
    find_point_feature,
    load_geospatial_layer,
)
from climate_monitor.models import DataSourceMetadata, GeocodedAddress, HazardAssessment
from climate_monitor.providers.hazards.base import HazardDataProvider
from climate_monitor.scoring import ScoringEngine, classify_confidence_level, classify_risk_level


class Rga2026Provider(HazardDataProvider):
    coverage_note = "France metropolitaine hors ville de Paris"

    def __init__(self, data_path: str | Path, score_mapping: dict[str, dict[str, float | str]]):
        self.data_path = Path(data_path)
        self.score_mapping = score_mapping
        self.engine = ScoringEngine()
        self._layer = None

    def _load_layer(self):
        if self._layer is None:
            self._layer = load_geospatial_layer(self.data_path)
        return self._layer

    def assess(
        self,
        geocoded_address: GeocodedAddress,
        vulnerability_score: float,
        adaptation_factor: float = 1.0,
    ) -> HazardAssessment:
        metadata = DataSourceMetadata(
            provider="Georisques",
            source_name="Carte d'exposition au retrait-gonflement des argiles - version 2026",
            reference_date="2026-01-09",
            resolution="Zonage polygonal officiel",
            data_status="reelle",
            availability="disponible",
            confidence_level="eleve",
            url="https://www.georisques.gouv.fr/donnees/bases-de-donnees/retrait-gonflement-des-argiles-version-2026",
            comment=(
                "Classe officielle d'exposition. La conversion vers un score sur 100 "
                "reste une convention interne au demonstrateur."
            ),
        )

        try:
            layer = self._load_layer()
        except GeospatialError as exc:
            return self._build_unavailable_assessment(
                metadata=metadata.model_copy(update={"availability": "indisponible"}),
                reason=str(exc),
            )

        feature = find_point_feature(
            layer=layer,
            latitude=geocoded_address.latitude,
            longitude=geocoded_address.longitude,
        )
        if feature is None:
            if geocoded_address.department_code == "75" or (
                geocoded_address.city or ""
            ).lower() == "paris":
                reason = "Donnee RGA non disponible pour ce territoire dans la source selectionnee."
            else:
                reason = "Le point geocode ne croise aucun polygone RGA dans la couche locale."
            return self._build_unavailable_assessment(
                metadata=metadata.model_copy(update={"availability": "indisponible"}),
                reason=reason,
            )

        source_class = self._extract_source_class(feature)
        if source_class is None:
            return self._build_unavailable_assessment(
                metadata=metadata.model_copy(update={"availability": "partielle"}),
                reason="Niveau d'exposition RGA introuvable dans la couche preparee.",
            )

        normalized_class = str(source_class).strip().lower()
        mapping = self.score_mapping.get(normalized_class)
        if mapping is None:
            return self._build_unavailable_assessment(
                metadata=metadata.model_copy(update={"availability": "partielle"}),
                reason=f"Classe officielle RGA inconnue: {source_class}",
            )

        hazard_score = float(mapping["demo_score"])
        official_label = str(mapping.get("official_label", source_class))
        physical_score = self.engine.compute_hazard_score(
            hazard_score=hazard_score,
            exposure_score=hazard_score,
            vulnerability_score=vulnerability_score,
            adaptation_factor=adaptation_factor,
        )
        confidence_score = 92.0
        map_geometry = extract_local_polygon_geojson(
            layer,
            feature.get("id_zone_rga"),
        )
        if map_geometry is not None:
            map_geometry["properties"] = {
                "label": f"RGA 2026 - {official_label}",
                "source_exposure_label": official_label,
                "id_zone_rga": feature.get("id_zone_rga"),
            }

        return HazardAssessment(
            hazard_id="clay_shrink_swell",
            hazard_name="Retrait-gonflement des argiles",
            description="Classe officielle d'exposition au retrait-gonflement des argiles.",
            applicable=True,
            hazard_score=hazard_score,
            exposure_score=hazard_score,
            vulnerability_score=vulnerability_score,
            adaptation_factor=adaptation_factor,
            physical_risk_score=physical_score,
            qualitative_level=classify_risk_level(physical_score),
            explanation=(
                f"Classe officielle detectee: {official_label}. "
                "La conversion en score sur 100 suit une convention interne de demonstration."
            ),
            confidence_score=confidence_score,
            confidence_level=classify_confidence_level(confidence_score),
            data_status="reelle",
            availability="disponible",
            period_reference="arrete du 9 janvier 2026",
            geographic_resolution="zonage polygonal officiel",
            source_metadata=metadata,
            methodological_comment=(
                "La classe d'exposition provient de la source officielle. "
                "Sa conversion en score de 0 a 100 constitue une convention interne "
                "au demonstrateur et non une notation reglementaire."
            ),
            source_exposure_class=normalized_class,
            source_exposure_label=official_label,
            source_exposure_reference=str(feature.get("id_zone_rga") or ""),
            map_geometry=map_geometry,
        )

    def _extract_source_class(self, feature) -> str | None:
        candidates = [
            "source_exposure_class",
            "niveau",
            "NIVEAU",
            "classe",
            "CLASSE",
            "alearg",
            "ALEARG",
            "alea",
            "ALEA",
        ]
        for column in candidates:
            if column in feature.index and feature[column] not in (None, ""):
                return self._normalize_class_value(feature[column])
        return None

    def _normalize_class_value(self, value: object) -> str:
        text = str(value).strip().lower()
        if text in {"1", "faible", "exposition faible"}:
            return "faible"
        if text in {"2", "moyen", "moyenne", "exposition moyenne"}:
            return "moyen"
        if text in {"3", "fort", "forte", "exposition forte"}:
            return "fort"
        return text

    def _build_unavailable_assessment(
        self,
        metadata: DataSourceMetadata,
        reason: str,
    ) -> HazardAssessment:
        confidence_score = 42.0 if metadata.availability == "partielle" else 35.0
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
            availability=metadata.availability,
            period_reference="arrete du 9 janvier 2026",
            geographic_resolution="zonage polygonal officiel",
            source_metadata=metadata,
            methodological_comment=(
                "L'absence de couverture ou de fichier exploitable n'est pas interpretee "
                "comme un risque faible."
            ),
            data_unavailable_reason=reason,
        )
