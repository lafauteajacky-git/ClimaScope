from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

import requests

from climate_monitor.models import AddressInput, GeocodedAddress

from .base import GeocodingProvider

LOGGER = logging.getLogger(__name__)


class GeocodingError(RuntimeError):
    pass


class IgnGeoplateformeGeocodingProvider(GeocodingProvider):
    search_url = "https://data.geopf.fr/geocodage/search"

    def __init__(
        self,
        timeout_seconds: int = 10,
        max_results: int = 5,
        user_agent: str = "ClimateExposureMonitor/1.0",
        session: requests.Session | None = None,
    ):
        self.timeout_seconds = timeout_seconds
        self.max_results = max_results
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": user_agent})

    def geocode(self, address_input: AddressInput) -> GeocodedAddress | None:
        try:
            response = self.session.get(
                self.search_url,
                params={
                    "q": address_input.input_address,
                    "limit": self.max_results,
                    "index": "address",
                },
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
        except requests.Timeout as exc:
            raise GeocodingError("Le service de geocodage IGN a expire.") from exc
        except requests.RequestException as exc:
            raise GeocodingError("Le service de geocodage IGN est indisponible.") from exc

        try:
            payload = response.json()
        except ValueError as exc:
            raise GeocodingError("La reponse du geocodage IGN n'est pas un JSON valide.") from exc
        features = payload.get("features")
        if not isinstance(features, list):
            raise GeocodingError("La reponse du geocodage IGN est mal formee.")
        if not features:
            return None

        feature = self._select_best_feature(features)
        geometry = feature.get("geometry") or {}
        properties = feature.get("properties") or {}
        coordinates = geometry.get("coordinates")
        if not isinstance(coordinates, list) or len(coordinates) != 2:
            raise GeocodingError("La reponse du geocodage IGN ne contient pas de coordonnees.")

        longitude, latitude = coordinates
        normalized_address = properties.get("label")
        if not normalized_address:
            raise GeocodingError(
                "La reponse du geocodage IGN ne contient pas d'adresse normalisee."
            )

        result_score = round(float(properties.get("score", 0)) * 100, 1)
        precision = self._map_precision(properties.get("type"))
        return GeocodedAddress(
            normalized_address=normalized_address,
            latitude=float(latitude),
            longitude=float(longitude),
            precision=precision,
            provider="IGN Geoplateforme",
            confidence_score=result_score,
            result_score=result_score,
            result_type=str(properties.get("type")) if properties.get("type") else None,
            city=properties.get("city"),
            postcode=properties.get("postcode"),
            city_code=properties.get("citycode"),
            department_code=properties.get("depcode"),
            context=properties.get("context"),
            provider_id=properties.get("id"),
            provider_kind="ign_geoplateforme",
            consulted_at=datetime.now(UTC),
        )

    def _select_best_feature(self, features: list[dict[str, Any]]) -> dict[str, Any]:
        ranked = sorted(
            features,
            key=lambda feature: (
                float((feature.get("properties") or {}).get("score", 0)),
                float((feature.get("properties") or {}).get("importance", 0)),
            ),
            reverse=True,
        )
        top = ranked[0]
        if len(ranked) > 1:
            top_score = float((ranked[0].get("properties") or {}).get("score", 0))
            next_score = float((ranked[1].get("properties") or {}).get("score", 0))
            if abs(top_score - next_score) < 0.02:
                LOGGER.info("Geocodage IGN: plusieurs candidats proches, meilleur score retenu.")
        return top

    @staticmethod
    def _map_precision(result_type: Any) -> str:
        mapping = {
            "housenumber": "adresse",
            "street": "adresse",
            "locality": "commune",
            "municipality": "commune",
        }
        return mapping.get(str(result_type), "adresse")
