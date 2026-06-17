from __future__ import annotations

from abc import ABC, abstractmethod

from climate_monitor.models import (
    AddressInput,
    GeocodedAddress,
    HazardAssessment,
    PhysicalRiskAssessment,
)


class GeocoderProvider(ABC):
    @abstractmethod
    def geocode(self, address_input: AddressInput) -> GeocodedAddress | None:
        raise NotImplementedError


class AssessmentProvider(ABC):
    @abstractmethod
    def assess(self, geocoded_address: GeocodedAddress, **kwargs) -> PhysicalRiskAssessment:
        raise NotImplementedError


class HazardProvider(ABC):
    @abstractmethod
    def assess(self, geocoded_address: GeocodedAddress, **kwargs) -> HazardAssessment:
        raise NotImplementedError
