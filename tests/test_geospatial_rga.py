from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import Polygon

from climate_monitor.geospatial import (
    GeospatialError,
    build_point_geodataframe,
    find_point_feature,
    load_geospatial_layer,
)


def build_layer() -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        [{"id_zone_rga": "zone-1", "source_exposure_class": "fort"}],
        geometry=[Polygon([(0, 0), (0, 1), (1, 1), (1, 0)])],
        crs="EPSG:4326",
    )


def test_build_point_geodataframe_reprojects_to_target_crs() -> None:
    point = build_point_geodataframe(48.8566, 2.3522, "EPSG:2154")
    assert str(point.crs) == "EPSG:2154"


def test_point_inside_polygon() -> None:
    feature = find_point_feature(build_layer(), 0.5, 0.5)
    assert feature is not None
    assert feature["id_zone_rga"] == "zone-1"


def test_point_outside_polygon() -> None:
    feature = find_point_feature(build_layer(), 2.0, 2.0)
    assert feature is None


def test_point_on_polygon_boundary_is_covered() -> None:
    feature = find_point_feature(build_layer(), 0.0, 0.5)
    assert feature is not None


def test_load_layer_without_crs_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dummy = tmp_path / "dummy.geojson"
    dummy.write_text("{}", encoding="utf-8")
    layer = build_layer()
    layer = layer.set_crs(None, allow_override=True)
    monkeypatch.setattr(gpd, "read_file", lambda _: layer)
    with pytest.raises(GeospatialError):
        load_geospatial_layer(dummy)


def test_load_layer_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(GeospatialError):
        load_geospatial_layer(tmp_path / "missing.parquet")
