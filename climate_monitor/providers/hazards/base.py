from __future__ import annotations

from abc import ABC, abstractmethod

from climate_monitor.models import GeocodedAddress, HazardAssessment


class HazardDataProvider(ABC):
    @abstractmethod
    def assess(self, geocoded_address: GeocodedAddress, **kwargs) -> HazardAssessment:
        raise NotImplementedError
