# Flood Module Architecture

## Objective

Le module Inondation separe strictement :

- l'ingestion des sources ;
- la standardisation geospatiale ;
- le calcul des scores ;
- la publication GeoParquet ;
- la jointure spatiale runtime ;
- l'ajustement de vulnerabilite ;
- l'affichage Streamlit.

## Runtime flow

```text
Adresse
-> geocodage
-> point geographique
-> jointure DuckDB Spatial
-> lecture des scores pre-calcules
-> ajustement de vulnerabilite
-> restitution Streamlit
```

## Main components

- `climate_monitor/domain`: modeles metier et interfaces futures
- `climate_monitor/application`: scoring, confiance, vulnerabilite, aggregation
- `climate_monitor/infrastructure/repositories`: repository spatial DuckDB
- `climate_monitor/pipelines/flood`: pipeline offline
- `climate_monitor/providers/hazards/flood_spatial.py`: adaptateur vers le contrat `HazardAssessment`
