from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, HttpUrl


class DataSourceMetadata(BaseModel):
    provider: str
    source_name: str
    reference_date: str
    resolution: str
    data_status: Literal["reelle", "estimee", "simulee"]
    availability: Literal["disponible", "partielle", "indisponible"]
    confidence_level: Literal["faible", "moyen", "eleve"]
    url: HttpUrl | None = None
    comment: str

