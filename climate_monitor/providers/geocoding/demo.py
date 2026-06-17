from __future__ import annotations

import json
from pathlib import Path

from climate_monitor.models import AddressInput, GeocodedAddress

from .base import GeocodingProvider


class DemoGeocodingProvider(GeocodingProvider):
    def __init__(self, demo_data_path: str | Path):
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
                provider_kind="demo",
            )
            key = case["normalized_address"].lower()
            self._index[key] = geocoded
            self._aliases[case["display_name"].lower()] = key

    def geocode(self, address_input: AddressInput) -> GeocodedAddress | None:
        query = address_input.input_address.strip().lower()
        normalized_key = self._aliases.get(query, query)
        return self._index.get(normalized_key)
