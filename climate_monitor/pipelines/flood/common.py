from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from climate_monitor.services.config import load_yaml


@dataclass(slots=True)
class FloodPipelinePaths:
    root_dir: Path

    @property
    def config(self) -> dict:
        return load_yaml(self.root_dir / "config" / "data_paths.yml")["flood"]

    @property
    def raw_dir(self) -> Path:
        return self.root_dir / self.config["raw_dir"]

    @property
    def staging_dir(self) -> Path:
        return self.root_dir / self.config["staging_dir"]

    @property
    def curated_dir(self) -> Path:
        return self.root_dir / self.config["curated_dir"]

    @property
    def output_dir(self) -> Path:
        return self.root_dir / self.config["output_dir"]

    @property
    def fixture_input_path(self) -> Path:
        return self.root_dir / self.config["fixture_input_path"]


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def write_json(path: Path, payload: dict) -> None:
    ensure_parent(path)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")


def file_checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file_handle:
        while True:
            chunk = file_handle.read(8192)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()
