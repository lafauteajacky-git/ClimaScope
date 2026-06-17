# Flood Score

## Mechanisms

- `river_overflow`
- `surface_runoff`
- `groundwater_rise`

## Mechanism formula

```text
0.45 * frequency
+ 0.35 * depth
+ 0.15 * dynamics
+ 0.05 * duration
```

## Aggregation rule

```text
FloodHazardScore = max(mechanism scores)
```

Un mecanisme est significatif a partir de `40`.

## Missing data

- aucune composante manquante ne vaut zero ;
- les poids disponibles sont renormalises ;
- si le poids disponible est inferieur a `0.45`, le score du mecanisme devient indisponible.

## Internal vs official classes

- `official_hazard_class` reste une information source ;
- `hazard_score` est une convention interne du demonstrateur.
