from __future__ import annotations

from dataclasses import dataclass

from climate_monitor.domain import FloodHazardAssessment, FloodHazardIntensity, SpatialHazardOutput

from .flood_scoring_service import FloodScoringService


@dataclass(slots=True)
class FloodSpatialLookupService:
    scoring_service: FloodScoringService

    def build_hazard_assessment(
        self,
        outputs: list[SpatialHazardOutput],
        data_version: str,
    ) -> FloodHazardAssessment:
        assessments = []
        for output in outputs:
            intensity = FloodHazardIntensity(
                mechanism_code=output.mechanism_code or "river_overflow",
                return_period_years=output.return_period_years,
                frequency_class=output.attributes.get("frequency_class"),
                depth_min_m=output.depth_min_m,
                depth_max_m=output.depth_max_m,
                velocity_class=output.velocity_class,
                duration_class=output.duration_class,
                water_type=output.water_type,
                source_hazard_class=output.source_class,
                source_regulatory_zone=output.source_regulatory_zone,
                source_name=output.source_name,
                source_date=output.source_date,
                source_resolution_m=output.source_resolution_m,
                native_crs=output.attributes.get("native_crs", "EPSG:4326"),
                data_status=output.data_status,
                coverage_status=(
                    "covered" if output.coverage_status == "covered" else "partial"
                ),
            )
            assessment = self.scoring_service.score_intensity(intensity)
            if output.hazard_score is not None:
                assessment.hazard_score = output.hazard_score
            if output.hazard_confidence_score is not None:
                assessment.confidence_score = output.hazard_confidence_score
            if output.frequency_score is not None:
                assessment.frequency_score = output.frequency_score
            if output.depth_score is not None:
                assessment.depth_score = output.depth_score
            if output.dynamics_score is not None:
                assessment.dynamics_score = output.dynamics_score
            if output.duration_score is not None:
                assessment.duration_score = output.duration_score
            assessments.append(assessment)

        return self.scoring_service.aggregate(assessments, data_version=data_version)
