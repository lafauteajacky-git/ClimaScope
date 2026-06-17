from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class GeoPoint(BaseModel):
    longitude: float = Field(ge=-180, le=180)
    latitude: float = Field(ge=-90, le=90)
    crs: str = "EPSG:4326"


class ScenarioMetadata(BaseModel):
    scenario_type: Literal["current", "future"] = "current"
    scenario_id: str | None = None
    warming_level: str | None = None
    climate_horizon: str | None = None
    reference_period: str | None = None
    projection_period: str | None = None
    emissions_scenario: str | None = None


class SpatialHazardOutput(BaseModel):
    spatial_id: str
    geometry: dict[str, Any] | None = None
    department_code: str | None = None
    hazard_code: str
    mechanism_code: str | None = None
    scenario_type: str = "current"
    scenario_id: str | None = None
    applicable: bool = True
    available: bool = True
    coverage_status: str
    hazard_score: float | None = Field(default=None, ge=0, le=100)
    hazard_confidence_score: float | None = Field(default=None, ge=0, le=100)
    frequency_score: float | None = Field(default=None, ge=0, le=100)
    depth_score: float | None = Field(default=None, ge=0, le=100)
    dynamics_score: float | None = Field(default=None, ge=0, le=100)
    duration_score: float | None = Field(default=None, ge=0, le=100)
    return_period_years: float | None = None
    depth_min_m: float | None = None
    depth_max_m: float | None = None
    velocity_class: str | None = None
    duration_class: str | None = None
    water_type: str | None = None
    source_class: str | None = None
    source_name: str
    source_date: str
    source_resolution_m: float | None = None
    native_resolution_m: float | None = None
    effective_resolution_m: float | None = None
    data_status: Literal["reelle", "estimee", "simulee"]
    methodology_version: str
    data_version: str
    config_version: str
    created_at: datetime
    source_regulatory_zone: str | None = None
    official_hazard_class: str | None = None
    dominant_source: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)
