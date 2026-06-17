from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from .hazard_models import GeoPoint, ScenarioMetadata


class FloodHazardIntensity(BaseModel):
    mechanism_code: Literal["river_overflow", "surface_runoff", "groundwater_rise"]
    return_period_years: float | None = None
    frequency_class: str | None = None
    depth_min_m: float | None = Field(default=None, ge=0)
    depth_max_m: float | None = Field(default=None, ge=0)
    velocity_class: str | None = None
    duration_class: str | None = None
    water_type: str | None = None
    source_hazard_class: str | None = None
    source_regulatory_zone: str | None = None
    source_name: str
    source_date: str
    source_resolution_m: float | None = None
    native_crs: str
    data_status: Literal["reelle", "estimee", "simulee"]
    coverage_status: Literal["covered", "partial", "uncovered"]


class FloodMechanismAssessment(BaseModel):
    mechanism_code: Literal["river_overflow", "surface_runoff", "groundwater_rise"]
    applicable: bool
    available: bool
    frequency_score: float | None = Field(default=None, ge=0, le=100)
    depth_score: float | None = Field(default=None, ge=0, le=100)
    dynamics_score: float | None = Field(default=None, ge=0, le=100)
    duration_score: float | None = Field(default=None, ge=0, le=100)
    available_component_weight: float = Field(ge=0, le=1)
    hazard_score: float | None = Field(default=None, ge=0, le=100)
    confidence_score: float = Field(ge=0, le=100)
    source_metadata: dict[str, str | float | None]
    missing_components: list[str] = Field(default_factory=list)
    calculation_details: dict[str, float | str | bool | None] = Field(default_factory=dict)


class FloodHazardAssessment(BaseModel):
    river_overflow: FloodMechanismAssessment | None = None
    surface_runoff: FloodMechanismAssessment | None = None
    groundwater_rise: FloodMechanismAssessment | None = None
    dominant_mechanism: str | None = None
    significant_mechanism_count: int = 0
    multi_mechanism_exposure: bool = False
    flood_hazard_score: float | None = Field(default=None, ge=0, le=100)
    hazard_confidence_score: float = Field(ge=0, le=100)
    data_gaps: list[str] = Field(default_factory=list)
    methodology_version: str
    data_version: str
    calculation_timestamp: datetime


class FloodVulnerabilityProfile(BaseModel):
    basement_present: bool | None = None
    critical_equipment_in_basement: bool | None = None
    ground_floor_occupied: bool | None = None
    refuge_floor_available: bool | None = None
    flood_barriers_present: bool | None = None
    critical_equipment_elevated: bool | None = None
    adaptation_measures_documented: bool | None = None
    activity_interruption_sensitivity: Literal["low", "medium", "high"] | None = None
    data_completeness_score: float = Field(ge=0, le=100)
    asset_type: str | None = None
    asset_usage: str | None = None
    building_surface_m2: float | None = None
    replacement_value: float | None = None
    replacement_value_currency: str | None = None
    replacement_value_year: int | None = None
    critical_equipment_location: str | None = None


class FloodPhysicalRiskAssessment(BaseModel):
    hazard_assessment: FloodHazardAssessment
    vulnerability_profile: FloodVulnerabilityProfile
    vulnerability_multiplier: float = Field(ge=0.75, le=1.25)
    physical_risk_score: float | None = Field(default=None, ge=0, le=100)
    qualitative_level: str
    risk_confidence_score: float = Field(ge=0, le=100)
    key_drivers: list[str] = Field(default_factory=list)
    mitigating_factors: list[str] = Field(default_factory=list)
    due_diligence_recommendations: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class DamageEstimate(BaseModel):
    function_id: str
    function_version: str
    damage_ratio_min: float | None = None
    damage_ratio_max: float | None = None
    damage_amount_min: float | None = None
    damage_amount_max: float | None = None
    currency: str | None = None
    currency_year: int | None = None
    confidence_score: float = Field(ge=0, le=100)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class ModelUncertainty(BaseModel):
    uncertainty_lower: float | None = None
    uncertainty_upper: float | None = None
    ensemble_size: int | None = None
    model_spread: float | None = None


class ClimateScenario(BaseModel):
    location: GeoPoint
    metadata: ScenarioMetadata = Field(default_factory=ScenarioMetadata)
    warming_level: str | None = None
    climate_horizon: str | None = None
    regional_climate_model: str | None = None
    climate_model: str | None = None
    downscaling_method: str | None = None
    hydrological_model: str | None = None
    hydraulic_model: str | None = None
