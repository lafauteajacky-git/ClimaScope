from __future__ import annotations

from abc import ABC, abstractmethod

from climate_monitor.models import AddressInput, GeocodedAddress


class GeocodingProvider(ABC):
    @abstractmethod
    def geocode(self, address_input: AddressInput) -> GeocodedAddress | None:
        raise NotImplementedError
