from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import requests

ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw" / "rga"
WFS_URL = "https://georisques.gouv.fr/services"
SOURCE_PAGE = (
    "https://www.georisques.gouv.fr/donnees/bases-de-donnees/"
    "retrait-gonflement-des-argiles-version-2026"
)


def download_department(department_code: str, output_path: Path, timeout_seconds: int) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists():
        raise FileExistsError(f"Le fichier existe deja: {output_path}")

    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeNames": "ALEARG_REALISE",
        "outputFormat": "application/json; subtype=geojson; charset=utf-8",
        "cql_filter": f"insee_dep='{department_code}'",
    }
    response = requests.get(WFS_URL, params=params, timeout=timeout_seconds)
    response.raise_for_status()
    if not response.text.strip():
        raise RuntimeError(
            "Le service WFS a repondu sans contenu. "
            "Utilisez l'option manuelle si le telechargement automatique n'est pas stable."
        )
    output_path.write_text(response.text, encoding="utf-8")


def print_manual_guidance() -> None:
    print("Telechargement manuel recommande si l'automatisation est instable.")
    print(f"Source officielle: {SOURCE_PAGE}")
    print("Couverture: France metropolitaine hors ville de Paris")
    print("Format annonce: Shapefile / Lambert-93 (RGF93)")
    print(f"Dossier cible: {RAW_DIR}")
    print(f"Date de consultation recommandee a conserver: {date.today().isoformat()}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--department", help="Code departement a telecharger via WFS")
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    if not args.department:
        print_manual_guidance()
        return

    output_path = RAW_DIR / f"rga_2026_dep_{args.department}.geojson"
    download_department(args.department, output_path, args.timeout)
    print(f"Telechargement termine: {output_path}")
    print(f"Source: {SOURCE_PAGE}")
    print(f"Date de telechargement: {date.today().isoformat()}")


if __name__ == "__main__":
    main()
