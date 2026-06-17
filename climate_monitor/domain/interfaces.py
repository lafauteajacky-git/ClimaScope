from __future__ import annotations

from typing import Protocol

from .flood_models import (
    ClimateScenario,
    DamageEstimate,
    FloodHazardIntensity,
    FloodVulnerabilityProfile,
)
from .hazard_models import GeoPoint, SpatialHazardOutput


class SpatialHazardRepository(Protocol):
    def find_at_point(
        self,
        longitude: float,
        latitude: float,
        hazard_code: str,
        department_code: str | None = None,
    ) -> list[SpatialHazardOutput]:
        ...


class DamageFunction(Protocol):
    def estimate(
        self,
        hazard_intensity: FloodHazardIntensity,
        asset_profile: FloodVulnerabilityProfile,
    ) -> DamageEstimate:
        ...


class ScenarioHazardProvider(Protocol):
    def get_hazard(
        self,
        location: GeoPoint,
        scenario: ClimateScenario,
    ) -> FloodHazardIntensity:
        ...
