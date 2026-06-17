from __future__ import annotations

from dataclasses import dataclass

from climate_monitor.domain import FloodHazardAssessment, FloodVulnerabilityProfile


@dataclass(slots=True)
class FloodConfidenceService:
    config: dict

    def compute_hazard_confidence(
        self,
        hazard_assessment: FloodHazardAssessment,
    ) -> float:
        if hazard_assessment.flood_hazard_score is None:
            return 25.0

        mechanism_scores = [
            assessment.confidence_score
            for assessment in [
                hazard_assessment.river_overflow,
                hazard_assessment.surface_runoff,
                hazard_assessment.groundwater_rise,
            ]
            if assessment is not None
        ]
        component_completeness = max(0.0, 100.0 - len(hazard_assessment.data_gaps) * 10)
        base = (
            float(self.config["hazard_confidence_weights"]["source_quality"]) * 85
            + float(self.config["hazard_confidence_weights"]["spatial_resolution"]) * 80
            + float(self.config["hazard_confidence_weights"]["component_completeness"])
            * component_completeness
            + float(self.config["hazard_confidence_weights"]["data_freshness"]) * 75
        )
        if mechanism_scores:
            base = (base + sum(mechanism_scores) / len(mechanism_scores)) / 2
        return round(max(0.0, min(100.0, base)), 1)

    def compute_risk_confidence(
        self,
        hazard_confidence: float,
        profile: FloodVulnerabilityProfile,
    ) -> float:
        result = (
            float(self.config["risk_confidence_weights"]["hazard_confidence"]) * hazard_confidence
            + float(self.config["risk_confidence_weights"]["asset_data_completeness"])
            * profile.data_completeness_score
        )
        return round(max(0.0, min(100.0, result)), 1)
