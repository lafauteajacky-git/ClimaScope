from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from climate_monitor.models import AddressInput, AssetCharacteristics, PhysicalRiskAssessment
from climate_monitor.providers import CompositeGeocoder, DemoAssessmentProvider

from .config import load_yaml


@dataclass(slots=True)
class AssessmentService:
    root_dir: Path
    hazard_weights: dict[str, float] = field(init=False)
    demo_data_path: Path = field(init=False)
    geocoder: CompositeGeocoder = field(init=False)
    assessment_provider: DemoAssessmentProvider = field(init=False)

    def __post_init__(self) -> None:
        scoring_config = load_yaml(self.root_dir / "config" / "scoring.yml")
        self.hazard_weights = scoring_config["hazard_weights"]
        self.demo_data_path = self.root_dir / "data" / "demo" / "demo_cases.json"
        self.geocoder = CompositeGeocoder(self.demo_data_path)
        self.assessment_provider = DemoAssessmentProvider(self.demo_data_path, self.hazard_weights)

    def list_demo_addresses(self) -> list[str]:
        return [case["display_name"] for case in self.assessment_provider.list_demo_cases()]

    def geocode(self, address: str, mode: str) -> tuple[bool, str, object | None]:
        result = self.geocoder.geocode(AddressInput(input_address=address, mode=mode))
        if result is None:
            return (
                False,
                "Adresse introuvable. En mode demonstration, selectionnez une adresse prechargee. "
                "En mode reel, activez un provider externe ou utilisez un cas local connu.",
                None,
            )
        return True, "Adresse localisee avec succes.", result

    def assess(
        self,
        address: str,
        mode: str,
        asset: AssetCharacteristics | None = None,
    ) -> PhysicalRiskAssessment:
        ok, message, geocoded = self.geocode(address, mode)
        if not ok or geocoded is None:
            raise ValueError(message)
        return self.assessment_provider.assess(geocoded, asset)
