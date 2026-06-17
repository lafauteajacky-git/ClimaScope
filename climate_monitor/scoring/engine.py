from __future__ import annotations

from dataclasses import dataclass

from climate_monitor.models import HazardAssessment

from .rules import classify_risk_level, normalize_score


@dataclass(slots=True)
class ScoringEngine:
    risk_divisor: float = 10000

    def compute_hazard_score(
        self,
        hazard_score: float,
        exposure_score: float,
        vulnerability_score: float,
        adaptation_factor: float = 1.0,
    ) -> float:
        raw_score = hazard_score * exposure_score * vulnerability_score * adaptation_factor
        return normalize_score(raw_score / self.risk_divisor)

    def compute_global_score(
        self,
        hazard_assessments: list[HazardAssessment],
        hazard_weights: dict[str, float],
    ) -> tuple[float, str]:
        applicable = [
            hazard
            for hazard in hazard_assessments
            if hazard.applicable and hazard.physical_risk_score is not None
        ]
        if not applicable:
            return 0.0, classify_risk_level(0.0)

        applicable_weight_sum = sum(
            hazard_weights.get(hazard.hazard_id, 0.0) for hazard in applicable
        )
        if applicable_weight_sum == 0:
            return 0.0, classify_risk_level(0.0)

        score = 0.0
        for hazard in applicable:
            normalized_weight = hazard_weights.get(hazard.hazard_id, 0.0) / applicable_weight_sum
            score += (hazard.physical_risk_score or 0.0) * normalized_weight
        score = round(score, 1)
        return score, classify_risk_level(score)
