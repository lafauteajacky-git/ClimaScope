# ADR-002 Use GeoParquet for Flood Output

Decision: publier le resultat spatial Inondation en GeoParquet partitionne.

Reason:

- compatibilite forte avec GeoPandas ;
- stockage local simple ;
- lecture directe par DuckDB Spatial.
