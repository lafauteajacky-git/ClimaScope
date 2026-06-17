from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import duckdb

from climate_monitor.domain import SpatialHazardOutput

from .spatial_hazard_repository import SpatialHazardRepositoryError


@dataclass(slots=True)
class DuckDbSpatialRepository:
    root_dir: Path
    connection: duckdb.DuckDBPyConnection | None = field(default=None, init=False)

    def _get_connection(self) -> duckdb.DuckDBPyConnection:
        if self.connection is None:
            self.connection = duckdb.connect()
            self.connection.execute("LOAD spatial")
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
        records = []
        for row in rows:
            record = dict(zip(columns, row, strict=True))
            geometry_json = record.pop("geometry_json")
            if geometry_json:
                record["geometry"] = json.loads(geometry_json)
            record["created_at"] = self._to_datetime(record["created_at"])
            attributes = record.get("attributes")
            if isinstance(attributes, str):
                record["attributes"] = json.loads(attributes)
            elif attributes is None:
                record["attributes"] = {}
            records.append(SpatialHazardOutput(**record))
        return records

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

    @staticmethod
    def _to_datetime(value) -> datetime:
        if isinstance(value, datetime):
            return value
        return datetime.fromisoformat(str(value))
