# Runtime Spatial Lookup

## Rule

Le runtime ne recalcule jamais les composantes nationales d'aléa.

## Process

1. geocoder l'adresse ;
2. recuperer le departement ;
3. charger la partition utile ;
4. executer `ST_Intersects(point, geometry)` ;
5. recuperer les lignes par mecanisme ;
6. appliquer la regle du mecanisme dominant ;
7. ajuster la vulnerabilite.
