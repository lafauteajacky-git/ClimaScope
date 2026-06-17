from __future__ import annotations

from pathlib import Path

import geopandas as gpd
from shapely.geometry import Point, mapping


class GeospatialError(RuntimeError):
    pass


def load_geospatial_layer(path: str | Path) -> gpd.GeoDataFrame:
    layer_path = Path(path)
    if not layer_path.exists():
        raise GeospatialError(f"Couche geospatiale introuvable: {layer_path}")

    if layer_path.suffix.lower() == ".parquet":
        gdf = gpd.read_parquet(layer_path)
    else:
        gdf = gpd.read_file(layer_path)

    if gdf.empty:
        raise GeospatialError("La couche geospatiale est vide.")
    if gdf.crs is None:
        raise GeospatialError("La couche geospatiale ne declare aucun CRS.")

    invalid_mask = ~gdf.geometry.is_valid
    if invalid_mask.any():
        gdf = gdf.copy()
        gdf.loc[invalid_mask, "geometry"] = gdf.loc[invalid_mask, "geometry"].buffer(0)

    return gdf


def build_point_geodataframe(
    latitude: float,
    longitude: float,
    target_crs: str,
) -> gpd.GeoDataFrame:
    point_gdf = gpd.GeoDataFrame(
        [{"latitude": latitude, "longitude": longitude}],
        geometry=[Point(longitude, latitude)],
        crs="EPSG:4326",
    )
    return point_gdf.to_crs(target_crs)


def find_point_feature(
    layer: gpd.GeoDataFrame,
    latitude: float,
    longitude: float,
) -> gpd.GeoSeries | None:
    point_gdf = build_point_geodataframe(latitude, longitude, str(layer.crs))
    point = point_gdf.geometry.iloc[0]
    matches = layer[layer.geometry.covers(point)]
    if matches.empty:
        return None
    return matches.iloc[0]


def extract_local_polygon_geojson(
    layer: gpd.GeoDataFrame,
    feature_id: str | int | None,
) -> dict | None:
    if feature_id is None:
        return None
    id_column = "id_zone_rga" if "id_zone_rga" in layer.columns else None
    if id_column is None:
        return None
    matches = layer[layer[id_column] == feature_id]
    if matches.empty:
        return None
    feature = matches.iloc[0]
    return {
        "type": "Feature",
        "geometry": mapping(feature.geometry),
        "properties": {
            "id_zone_rga": feature.get("id_zone_rga"),
            "source_exposure_class": feature.get("source_exposure_class"),
            "source_exposure_label": feature.get("source_exposure_label"),
        },
    }
