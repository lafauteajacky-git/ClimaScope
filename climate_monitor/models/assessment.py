from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field

from .common import DataSourceMetadata
from .inputs import GeocodedAddress


class HazardAssessment(BaseModel):
    hazard_id: str
    hazard_name: str
    description: str
    applicable: bool = True
    hazard_score: float | None = Field(default=None, ge=0, le=100)
    exposure_score: float | None = Field(default=None, ge=0, le=100)
    vulnerability_score: float | None = Field(default=None, ge=0, le=100)
    adaptation_factor: float | None = Field(default=None, ge=0.5, le=1.5)
    physical_risk_score: float | None = Field(default=None, ge=0, le=100)
    qualitative_level: str
    explanation: str
    confidence_score: float = Field(ge=0, le=100)
    confidence_level: Literal["faible", "moyen", "eleve"]
    data_status: Literal["reelle", "estimee", "simulee"]
    availability: Literal["disponible", "partielle", "indisponible"]
    period_reference: str
    geographic_resolution: str
    source_metadata: DataSourceMetadata
    methodological_comment: str
    missing_inputs: list[str] = Field(default_factory=list)
    source_exposure_class: str | None = None
    source_exposure_label: str | None = None
    source_exposure_reference: str | None = None
    data_unavailable_reason: str | None = None
    map_geometry: dict[str, Any] | None = None
    details: dict[str, Any] | None = None


class PhysicalRiskAssessment(BaseModel):
    address: GeocodedAddress
    hazard_assessments: list[HazardAssessment]
    global_score: float = Field(ge=0, le=100)
    global_level: str
    confidence_score: float = Field(ge=0, le=100)
    confidence_level: Literal["faible", "moyen", "eleve"]
    top_risk_factors: list[str]
    missing_data: list[str]
    banking_impacts: list[str]
    analysis_date: date
    data_status_summary: str
    methodology_note: str
    data_status_counts: dict[str, int] = Field(default_factory=dict)
