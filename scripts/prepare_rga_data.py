from __future__ import annotations

import argparse
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw" / "rga"
PROCESSED_PATH = ROOT_DIR / "data" / "processed" / "rga_2026.parquet"

CLASS_COLUMNS = [
    "source_exposure_class",
    "niveau",
    "NIVEAU",
    "classe",
    "CLASSE",
    "ALEARG",
    "alearg",
    "alea",
    "ALEA",
]


def normalize_class_value(value: object) -> str:
    text = str(value).strip().lower()
    if text in {"1", "faible", "exposition faible"}:
        return "faible"
    if text in {"2", "moyen", "moyenne", "exposition moyenne"}:
        return "moyen"
    if text in {"3", "fort", "forte", "exposition forte"}:
        return "fort"
    return text


def read_layer(path: Path) -> gpd.GeoDataFrame:
    if path.suffix.lower() == ".parquet":
        gdf = gpd.read_parquet(path)
    else:
        gdf = gpd.read_file(path)
    if gdf.crs is None:
        raise ValueError(f"CRS absent pour {path}")
    invalid_mask = ~gdf.geometry.is_valid
    if invalid_mask.any():
        gdf = gdf.copy()
        gdf.loc[invalid_mask, "geometry"] = gdf.loc[invalid_mask, "geometry"].buffer(0)
    return gdf


def harmonize_layer(gdf: gpd.GeoDataFrame, class_column: str | None) -> gpd.GeoDataFrame:
    column = class_column or next((col for col in CLASS_COLUMNS if col in gdf.columns), None)
    if column is None:
        raise ValueError(
            "Aucune colonne de classe officielle detectee. "
            "Precisez --class-column selon le fichier source."
        )
    gdf = gdf.copy()
    gdf["source_exposure_class"] = gdf[column].map(normalize_class_value)
    label_map = {
        "faible": "Exposition faible",
        "moyen": "Exposition moyenne",
        "fort": "Exposition forte",
    }
    gdf["source_exposure_label"] = gdf["source_exposure_class"].map(label_map)
    if "id_zone_rga" not in gdf.columns:
        gdf["id_zone_rga"] = gdf.index.astype(str)
    return gdf[["id_zone_rga", "source_exposure_class", "source_exposure_label", "geometry"]]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", help="Fichier unique brut a preparer")
    parser.add_argument("--class-column", help="Nom de la colonne source pour la classe officielle")
    parser.add_argument("--output", default=str(PROCESSED_PATH))
    args = parser.parse_args()

    input_paths = [Path(args.input)] if args.input else sorted(RAW_DIR.glob("*"))
    input_paths = [path for path in input_paths if path.is_file()]
    if not input_paths:
        raise FileNotFoundError("Aucun fichier brut RGA trouve.")

    layers = [harmonize_layer(read_layer(path), args.class_column) for path in input_paths]
    gdf = gpd.GeoDataFrame(pd.concat(layers, ignore_index=True), crs=layers[0].crs)
    gdf = gdf.to_crs("EPSG:4326")

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_parquet(output_path, index=False)

    print(f"Fichier prepare: {output_path}")
    print(gdf["source_exposure_label"].value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()
