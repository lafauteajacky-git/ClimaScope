from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime

from climate_monitor.domain import (
    FloodHazardAssessment,
    FloodHazardIntensity,
    FloodMechanismAssessment,
)


@dataclass(slots=True)
class FloodScoringService:
    config: dict

    def score_intensity(self, intensity: FloodHazardIntensity) -> FloodMechanismAssessment:
        components, weights, missing = self._resolve_components(intensity)
        available_weight = round(sum(weights.values()), 2)
        minimum_weight = float(self.config["scoring"]["minimum_available_component_weight"])

        confidence_penalty = len(missing) * float(
            self.config["confidence"]["missing_component_penalty"]
        )
        confidence_score = max(
            20.0,
            min(
                100.0,
                float(self.config["confidence"]["base_hazard_confidence"]) - confidence_penalty,
            ),
        )

        if available_weight < minimum_weight:
            return FloodMechanismAssessment(
                mechanism_code=intensity.mechanism_code,
                applicable=intensity.coverage_status != "uncovered",
                available=False,
                frequency_score=components.get("frequency_score"),
                depth_score=components.get("depth_score"),
                dynamics_score=components.get("dynamics_score"),
                duration_score=components.get("duration_score"),
                available_component_weight=available_weight,
                hazard_score=None,
                confidence_score=round(confidence_score, 1),
                source_metadata=self._source_metadata(intensity),
                missing_components=missing,
                calculation_details={
                    "minimum_available_component_weight": minimum_weight,
                    "renormalized": False,
                    "insufficient_components": True,
                },
            )

        normalized_score = 0.0
        for key, score in components.items():
            component_key = key.replace("_score", "")
            original_weight = float(self.config["component_weights"][component_key])
            normalized_weight = original_weight / available_weight
            normalized_score += score * normalized_weight

        return FloodMechanismAssessment(
            mechanism_code=intensity.mechanism_code,
            applicable=intensity.coverage_status != "uncovered",
            available=True,
            frequency_score=components.get("frequency_score"),
            depth_score=components.get("depth_score"),
            dynamics_score=components.get("dynamics_score"),
            duration_score=components.get("duration_score"),
            available_component_weight=available_weight,
            hazard_score=round(normalized_score, 1),
            confidence_score=round(confidence_score, 1),
            source_metadata=self._source_metadata(intensity),
            missing_components=missing,
            calculation_details={
                "minimum_available_component_weight": minimum_weight,
                "renormalized": bool(missing),
                "insufficient_components": False,
            },
        )

    def aggregate(
        self,
        assessments: list[FloodMechanismAssessment],
        data_version: str,
    ) -> FloodHazardAssessment:
        by_code = {assessment.mechanism_code: assessment for assessment in assessments}
        available = [
            assessment
            for assessment in assessments
            if assessment.available and assessment.hazard_score is not None
        ]
        if not available:
            gaps = []
            for assessment in assessments:
                gaps.extend(
                    f"{assessment.mechanism_code}:{component}"
                    for component in assessment.missing_components
                )
            return FloodHazardAssessment(
                river_overflow=by_code.get("river_overflow"),
                surface_runoff=by_code.get("surface_runoff"),
                groundwater_rise=by_code.get("groundwater_rise"),
                dominant_mechanism=None,
                significant_mechanism_count=0,
                multi_mechanism_exposure=False,
                flood_hazard_score=None,
                hazard_confidence_score=25.0,
                data_gaps=gaps,
                methodology_version=self.config["metadata"]["methodology_version"],
                data_version=data_version,
                calculation_timestamp=datetime.now(UTC),
            )

        dominant = max(available, key=lambda assessment: assessment.hazard_score or 0.0)
        significant = [
            assessment
            for assessment in available
            if (assessment.hazard_score or 0.0) >= 40
        ]
        confidence = sum(assessment.confidence_score for assessment in available) / len(available)
        gaps = []
        for assessment in assessments:
            gaps.extend(
                f"{assessment.mechanism_code}:{component}"
                for component in assessment.missing_components
            )

        return FloodHazardAssessment(
            river_overflow=by_code.get("river_overflow"),
            surface_runoff=by_code.get("surface_runoff"),
            groundwater_rise=by_code.get("groundwater_rise"),
            dominant_mechanism=dominant.mechanism_code,
            significant_mechanism_count=len(significant),
            multi_mechanism_exposure=len(significant) >= 2,
            flood_hazard_score=dominant.hazard_score,
            hazard_confidence_score=round(confidence, 1),
            data_gaps=sorted(set(gaps)),
            methodology_version=self.config["metadata"]["methodology_version"],
            data_version=data_version,
            calculation_timestamp=datetime.now(UTC),
        )

    def _resolve_components(
        self,
        intensity: FloodHazardIntensity,
    ) -> tuple[dict[str, float], dict[str, float], list[str]]:
        components: dict[str, float] = {}
        weights: dict[str, float] = {}
        missing: list[str] = []

        frequency_score = self._score_frequency(intensity)
        if frequency_score is None:
            missing.append("frequency")
        else:
            components["frequency_score"] = frequency_score
            weights["frequency"] = float(self.config["component_weights"]["frequency"])

        depth_score = self._score_depth(intensity)
        if depth_score is None:
            missing.append("depth")
        else:
            components["depth_score"] = depth_score
            weights["depth"] = float(self.config["component_weights"]["depth"])

        dynamics_score = self._score_lookup(
            self.config["dynamics_scores"],
            intensity.velocity_class,
        )
        if dynamics_score is None:
            missing.append("dynamics")
        else:
            components["dynamics_score"] = dynamics_score
            weights["dynamics"] = float(self.config["component_weights"]["dynamics"])

        duration_score = self._score_lookup(
            self.config["duration_scores"],
            intensity.duration_class,
        )
        if duration_score is None:
            missing.append("duration")
        else:
            components["duration_score"] = duration_score
            weights["duration"] = float(self.config["component_weights"]["duration"])

        return components, weights, missing

    def _score_frequency(self, intensity: FloodHazardIntensity) -> float | None:
        if intensity.return_period_years is not None:
            for entry in self.config["frequency_scores"]:
                lower = entry.get("return_period_min")
                upper = entry.get("return_period_max")
                if lower is not None and intensity.return_period_years < float(lower):
                    continue
                if upper is not None and intensity.return_period_years > float(upper):
                    continue
                return float(entry["score"])
        if intensity.frequency_class:
            for entry in self.config["frequency_scores"]:
                if entry["name"] == intensity.frequency_class:
                    return float(entry["score"])
        return None

    def _score_depth(self, intensity: FloodHazardIntensity) -> float | None:
        if intensity.depth_max_m is None:
            return None
        for entry in self.config["depth_scores"]:
            lower = float(entry["min_m"])
            upper = entry.get("max_m")
            if intensity.depth_max_m < lower:
                continue
            if upper is not None and intensity.depth_max_m >= float(upper):
                continue
            return float(entry["score"])
        return None

    @staticmethod
    def _score_lookup(mapping: dict[str, int | float], key: str | None) -> float | None:
        if key is None:
            return None
        if key not in mapping:
            return None
        return float(mapping[key])

    @staticmethod
    def _source_metadata(intensity: FloodHazardIntensity) -> dict[str, str | float | None]:
        return {
            "source_name": intensity.source_name,
            "source_date": intensity.source_date,
            "source_resolution_m": intensity.source_resolution_m,
            "source_hazard_class": intensity.source_hazard_class,
            "source_regulatory_zone": intensity.source_regulatory_zone,
            "data_status": intensity.data_status,
        }
