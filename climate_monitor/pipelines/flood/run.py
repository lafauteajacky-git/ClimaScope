from __future__ import annotations

import argparse
from pathlib import Path

from .ingest import run_ingest
from .publish import run_publish
from .quality_report import run_quality_report
from .score import run_score
from .standardize import run_standardize
from .validate import run_validate


def run_pipeline(
    root_dir: Path,
    input_path: Path | None = None,
    data_version: str = "flood-demo-2026.06",
    force: bool = False,
) -> dict[str, str | list[str]]:
    ingested = run_ingest(root_dir, input_path)
    validation_path, _report = run_validate(root_dir, ingested)
    standardized = run_standardize(root_dir, ingested)
    scored = run_score(root_dir, standardized, data_version=data_version)
    quality = run_quality_report(root_dir, scored)
    files, manifest = run_publish(root_dir, scored, force=force)
    return {
        "ingested": str(ingested),
        "validation": str(validation_path),
        "standardized": str(standardized),
        "scored": str(scored),
        "quality": str(quality),
        "manifest": str(manifest),
        "published_files": [str(path) for path in files],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config")
    parser.add_argument("--input-path")
    parser.add_argument("--output-path")
    parser.add_argument("--department")
    parser.add_argument("--data-version", default="flood-demo-2026.06")
    parser.add_argument("--methodology-version")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--root-dir", default=".")
    args = parser.parse_args()
    result = run_pipeline(
        root_dir=Path(args.root_dir).resolve(),
        input_path=Path(args.input_path).resolve() if args.input_path else None,
        data_version=args.data_version,
        force=args.force,
    )
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
