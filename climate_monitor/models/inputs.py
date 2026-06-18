from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class AddressInput(BaseModel):
    input_address: str = Field(min_length=3)
    mode: Literal["demo", "real"] = "demo"

    @field_validator("input_address")
    @classmethod
    def normalize_spaces(cls, value: str) -> str:
        return " ".join(value.strip().split())


class GeocodedAddress(BaseModel):
    normalized_address: str
    latitude: float
    longitude: float
    precision: str
    provider: str
    confidence_score: float = Field(ge=0, le=100)
    result_score: float | None = Field(default=None, ge=0, le=100)
    result_type: str | None = None
    city: str | None = None
    postcode: str | None = None
    city_code: str | None = None
    department_code: str | None = None
    context: str | None = None
    provider_id: str | None = None
    provider_kind: Literal["demo", "ign_geoplateforme", "other"] = "demo"
    consulted_at: datetime | None = None

    @model_validator(mode="after")
    def infer_department_code(self) -> GeocodedAddress:
        if self.department_code:
            return self
        inferred = self._infer_department_code(self.postcode, self.city_code, self.context)
        if inferred:
            self.department_code = inferred
        return self

    @staticmethod
    def _infer_department_code(
        postcode: str | None,
        city_code: str | None,
        context: str | None,
    ) -> str | None:
        if city_code:
            normalized_city_code = str(city_code).strip().upper()
            if normalized_city_code.startswith("2A") or normalized_city_code.startswith("2B"):
                return normalized_city_code[:2]
            if len(normalized_city_code) >= 2 and normalized_city_code[:2].isdigit():
                return normalized_city_code[:2]
        if postcode:
            normalized_postcode = str(postcode).strip()
            if len(normalized_postcode) >= 2 and normalized_postcode[:2].isdigit():
                return normalized_postcode[:2]
        if context:
            parts = [part.strip() for part in str(context).split(",")]
            for part in parts:
                if len(part) >= 2 and part[:2].isdigit():
                    return part[:2]
        return None


class AssetCharacteristics(BaseModel):
    asset_type: str | None = None
    usage: Literal["residentiel", "tertiaire", "commercial", "industriel"] | None = None
    construction_year: int | None = Field(default=None, ge=1800, le=2100)
    basement_present: bool | None = None
    floor_count: int | None = Field(default=None, ge=0, le=200)
    flood_protection: bool | None = None
    cooling_system: bool | None = None
    approximate_value_eur: float | None = Field(default=None, ge=0)
