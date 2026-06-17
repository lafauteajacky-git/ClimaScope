# Spatial Output Database

## Why GeoParquet

- format compact ;
- support geospatial Python standard ;
- interrogeable localement ;
- bon candidat pour migration future vers PostGIS.

## MVP backend

Le MVP utilise DuckDB avec l'extension `spatial` pour faire le `point-in-polygon` sur les partitions `GeoParquet`.

## Partitioning

```text
data/outputs/hazard_scores/hazard=flood/department=XX/part-000.parquet
```

## Future migration

Le repository est abstrait afin de pouvoir remplacer DuckDB par PostGIS sans modifier l'interface Streamlit.
