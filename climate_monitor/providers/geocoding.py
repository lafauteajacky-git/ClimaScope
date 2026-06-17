from __future__ import annotations

import os
from pathlib import Path

import requests

from climate_monitor.models import AddressInput, GeocodedAddress

from .base import GeocoderProvider


class LocalDemoGeocoder(GeocoderProvider):
    def __init__(self, demo_data_path: str | Path):
        import json

        payload = json.loads(Path(demo_data_path).read_text(encoding="utf-8"))
        self._index: dict[str, GeocodedAddress] = {}
        self._aliases: dict[str, str] = {}
        for case in payload:
            geocoded = GeocodedAddress(
                normalized_address=case["normalized_address"],
                latitude=case["latitude"],
                longitude=case["longitude"],
                precision=case["precision"],
                provider=case["provider"],
                confidence_score=case["geocoding_confidence"],
            )
            self._index[case["normalized_address"].lower()] = geocoded
            self._aliases[case["display_name"].lower()] = case["normalized_address"].lower()

    def geocode(self, address_input: AddressInput) -> GeocodedAddress | None:
        query = address_input.input_address.strip().lower()
        normalized_key = self._aliases.get(query, query)
        return self._index.get(normalized_key)


class BanGeocoder(GeocoderProvider):
    def __init__(self, timeout_seconds: int = 5):
        self.timeout_seconds = timeout_seconds

    def geocode(self, address_input: AddressInput) -> GeocodedAddress | None:
        response = requests.get(
            "https://api-adresse.data.gouv.fr/search/",
            params={"q": address_input.input_address, "limit": 1},
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        features = response.json().get("features", [])
        if not features:
            return None
        feature = features[0]
        longitude, latitude = feature["geometry"]["coordinates"]
        properties = feature["properties"]
        score = round(float(properties.get("score", 0)) * 100, 1)
        precision = "adresse" if properties.get("type") == "housenumber" else "commune"
        return GeocodedAddress(
            normalized_address=properties["label"],
            latitude=latitude,
            longitude=longitude,
            precision=precision,
            provider="BAN",
            confidence_score=score,
        )


class CompositeGeocoder(GeocoderProvider):
    def __init__(self, demo_data_path: str | Path):
        self.local = LocalDemoGeocoder(demo_data_path)
        self.use_external = os.getenv("USE_BAN_GEOCODER", "false").lower() == "true"
        self.external = BanGeocoder(timeout_seconds=int(os.getenv("BAN_GEOCODER_TIMEOUT", "5")))

    def geocode(self, address_input: AddressInput) -> GeocodedAddress | None:
        local_result = self.local.geocode(address_input)
        if local_result is not None:
            return local_result
        if address_input.mode == "demo":
            return None
        if not self.use_external:
            return None
        try:
            return self.external.geocode(address_input)
        except requests.RequestException:
            return None

