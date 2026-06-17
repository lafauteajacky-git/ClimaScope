from __future__ import annotations

import argparse
from pathlib import Path

from climate_monitor.infrastructure.providers.flood import DemoFloodSourceProvider

from .common import FloodPipelinePaths, ensure_parent


def run_ingest(root_dir: Path, input_path: Path | None = None) -> Path:
    paths = FloodPipelinePaths(root_dir)
    source_path = input_path or paths.fixture_input_path
    provider = DemoFloodSourceProvider(source_path)
    gdf = provider.read()
    output_path = paths.staging_dir / "ingested_flood_source.parquet"
    ensure_parent(output_path)
    gdf.to_parquet(output_path, index=False)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-path")
    parser.add_argument("--root-dir", default=".")
    args = parser.parse_args()
    output = run_ingest(
        root_dir=Path(args.root_dir).resolve(),
        input_path=Path(args.input_path).resolve() if args.input_path else None,
    )
    print(output)


if __name__ == "__main__":
    main()
