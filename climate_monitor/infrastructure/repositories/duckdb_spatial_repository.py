from __future__ import annotations

import glob
import json
import math
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import duckdb
import geopandas as gpd
from shapely.geometry import Point

from climate_monitor.domain import SpatialHazardOutput

from .spatial_hazard_repository import SpatialHazardRepositoryError


@dataclass(slots=True)
class DuckDbSpatialRepository:
    root_dir: Path
    connection: duckdb.DuckDBPyConnection | None = field(default=None, init=False)
    spatial_extension_loaded: bool = field(default=False, init=False)

    def _get_connection(self) -> duckdb.DuckDBPyConnection:
        if self.connection is None:
            self.connection = duckdb.connect()
            try:
                self.connection.execute("LOAD spatial")
                self.spatial_extension_loaded = True
            except duckdb.Error:
                self.spatial_extension_loaded = False
        return self.connection

    def find_at_point(
        self,
        longitude: float,
        latitude: float,
        hazard_code: str,
        department_code: str | None = None,
    ) -> list[SpatialHazardOutput]:
        parquet_target = self._resolve_partition_target(hazard_code, department_code)
        if parquet_target is None:
            return []
        if isinstance(parquet_target, Path) and not parquet_target.exists():
            return []

        con = self._get_connection()
        if not self.spatial_extension_loaded:
            return self._find_at_point_with_geopandas(
                parquet_target=parquet_target,
                longitude=longitude,
                latitude=latitude,
                hazard_code=hazard_code,
            )

        sql = """
            SELECT
                spatial_id,
                department_code,
                hazard_code,
                mechanism_code,
                scenario_type,
                scenario_id,
                applicable,
                available,
                coverage_status,
                hazard_score,
                hazard_confidence_score,
                frequency_score,
                depth_score,
                dynamics_score,
                duration_score,
                return_period_years,
                depth_min_m,
                depth_max_m,
                velocity_class,
                duration_class,
                water_type,
                source_class,
                source_name,
                source_date,
                source_resolution_m,
                native_resolution_m,
                effective_resolution_m,
                data_status,
                methodology_version,
                data_version,
                config_version,
                created_at,
                source_regulatory_zone,
                official_hazard_class,
                dominant_source,
                attributes,
                ST_AsGeoJSON(geometry) AS geometry_json
            FROM read_parquet(?)
            WHERE hazard_code = ?
              AND ST_Intersects(
                    geometry,
                    ST_Point(?, ?)
              )
        """
        try:
            rows = con.execute(
                sql,
                [str(parquet_target), hazard_code, longitude, latitude],
            ).fetchall()
        except duckdb.Error as exc:
            raise SpatialHazardRepositoryError(str(exc)) from exc

        columns = [description[0] for description in con.description]
        return [self._build_output(dict(zip(columns, row, strict=True))) for row in rows]

    def _resolve_partition_target(
        self,
        hazard_code: str,
        department_code: str | None,
    ) -> Path | str | None:
        hazard_dir = self.root_dir / "data" / "outputs" / "hazard_scores" / f"hazard={hazard_code}"
        if department_code:
            candidate = hazard_dir / f"department={department_code}" / "part-000.parquet"
            if candidate.exists():
                return candidate
        candidates = sorted(hazard_dir.glob("department=*/part-000.parquet"))
        if not candidates:
            return None
        if department_code is None:
            return str(hazard_dir / "department=*/part-000.parquet")
        return hazard_dir / f"department={department_code}" / "part-000.parquet"

    def _find_at_point_with_geopandas(
        self,
        parquet_target: Path | str,
        longitude: float,
        latitude: float,
        hazard_code: str,
    ) -> list[SpatialHazardOutput]:
        point = Point(longitude, latitude)
        records: list[SpatialHazardOutput] = []
        for parquet_path in self._iter_parquet_files(parquet_target):
            try:
                layer = gpd.read_parquet(parquet_path)
            except Exception as exc:  # pragma: no cover - backend-specific read errors
                raise SpatialHazardRepositoryError(str(exc)) from exc
            if layer.empty or "geometry" not in layer:
                continue
            if layer.crs is None:
                raise SpatialHazardRepositoryError(
                    f"CRS absent pour la couche Inondation: {parquet_path}"
                )
            point_series = gpd.GeoSeries([point], crs="EPSG:4326").to_crs(layer.crs)
            point_in_layer_crs = point_series.iloc[0]
            subset = layer[layer["hazard_code"] == hazard_code]
            if subset.empty:
                continue
            matches = subset[subset.geometry.intersects(point_in_layer_crs)]
            for _, row in matches.iterrows():
                records.append(self._build_output(row.to_dict()))
        return records

    @staticmethod
    def _iter_parquet_files(parquet_target: Path | str) -> list[Path]:
        if isinstance(parquet_target, Path):
            return [parquet_target]
        return [Path(path) for path in sorted(glob.glob(parquet_target))]

    def _build_output(self, record: dict) -> SpatialHazardOutput:
        geometry_value = record.pop("geometry_json", None)
        if geometry_value:
            record["geometry"] = json.loads(geometry_value)
        elif "geometry" in record and record["geometry"] is not None:
            record["geometry"] = record["geometry"].__geo_interface__
        record = {key: self._normalize_value(value) for key, value in record.items()}
        record["created_at"] = self._to_datetime(record["created_at"])
        attributes = record.get("attributes")
        if isinstance(attributes, str):
            record["attributes"] = json.loads(attributes)
        elif attributes is None:
            record["attributes"] = {}
        return SpatialHazardOutput(**record)

    @staticmethod
    def _normalize_value(value):
        if value is None:
            return None
        if hasattr(value, "item") and not isinstance(value, (str, bytes, dict, list, tuple)):
            try:
                value = value.item()
            except Exception:
                pass
        if isinstance(value, float) and math.isnan(value):
            return None
        if str(type(value)).endswith("NAType'>"):
            return None
        return value

    @staticmethod
    def _to_datetime(value) -> datetime:
        if isinstance(value, datetime):
            return value
        return datetime.fromisoformat(str(value))
