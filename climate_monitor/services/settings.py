from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _to_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "oui", "on"}


@dataclass(slots=True)
class Settings:
    geocoding_provider: str = "ign_geoplateforme"
    enable_real_geocoding: bool = True
    geocoding_timeout_seconds: int = 10
    geocoding_max_results: int = 5
    geocoding_user_agent: str = "ClimateExposureMonitor/1.0"
    rga_processed_path: str = "data/processed/rga_2026.parquet"
    enable_real_rga: bool = True
    enable_damage_model: bool = False
    enable_future_scenarios: bool = False

    @classmethod
    def from_env(cls, root_dir: Path) -> Settings:
        return cls(
            geocoding_provider=os.getenv("GEOCODING_PROVIDER", "ign_geoplateforme"),
            enable_real_geocoding=_to_bool(os.getenv("ENABLE_REAL_GEOCODING"), True),
            geocoding_timeout_seconds=int(os.getenv("GEOCODING_TIMEOUT_SECONDS", "10")),
            geocoding_max_results=int(os.getenv("GEOCODING_MAX_RESULTS", "5")),
            geocoding_user_agent=os.getenv(
                "GEOCODING_USER_AGENT",
                "ClimateExposureMonitor/1.0 (+local-demo)",
            ),
            rga_processed_path=os.getenv(
                "RGA_PROCESSED_PATH",
                str(root_dir / "data" / "processed" / "rga_2026.parquet"),
            ),
            enable_real_rga=_to_bool(os.getenv("ENABLE_REAL_RGA"), True),
            enable_damage_model=_to_bool(os.getenv("ENABLE_DAMAGE_MODEL"), False),
            enable_future_scenarios=_to_bool(os.getenv("ENABLE_FUTURE_SCENARIOS"), False),
        )
