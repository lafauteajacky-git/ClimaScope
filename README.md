# Climate Exposure Monitor

Climate Exposure Monitor est un demonstrateur Streamlit de risque climatique physique a l'echelle d'un actif en France metropolitaine. Il transforme une adresse en diagnostic visuel, explicable et documente pour des institutions financieres.

Le depot couvre maintenant :

- un geocodage utilisateur via IGN Geoplateforme ;
- une chaine RGA 2026 locale ;
- un module Inondation avec pipeline offline, base spatiale GeoParquet et lookup DuckDB Spatial ;
- quatre autres aleas encore simules.

## Perimetre actuel

- saisie ou selection d'une adresse ;
- geocodage encapsule via provider ;
- cartographie de l'actif ;
- evaluation de six aleas physiques ;
- score global et sous-scores ;
- score de confiance distinct ;
- explications des facteurs de risque ;
- traduction qualitative pour un preteur ;
- transparence sur les sources, limites et donnees simulees.

## Aleas couverts

- Inondation
- Retrait-gonflement des argiles
- Chaleur extreme
- Secheresse
- Feux de foret
- Submersion marine

## Architecture

```text
.
|-- app.py
|-- pages/
|-- climate_monitor/
|   |-- application/
|   |-- domain/
|   |-- geospatial/
|   |-- infrastructure/
|   |-- models/
|   |-- pipelines/
|   |-- providers/
|   |-- scoring/
|   |-- services/
|   `-- ui/
|-- config/
|-- data/
|   |-- demo/
|   |-- outputs/
|   `-- processed/
|-- docs/
`-- tests/
```

## Modes de fonctionnement

### Mode demonstration

- aucune dependance reseau pour les cas precharges ;
- geocodage local sur cinq adresses ;
- module Inondation base sur une base spatiale synthetique versionnee ;
- autres aleas principalement simules.

### Mode reel

- saisie libre d'une adresse en France metropolitaine ;
- geocodage via IGN Geoplateforme ;
- lookup Inondation dans la base spatiale locale, avec fallback departemental simule
  quand la couverture locale detaillee n'existe pas encore ;
- lookup RGA dans la couche preparee localement ;
- autres aleas encore simules.

## Module Inondation

Le module Inondation suit trois niveaux distincts :

- score d'alea par mecanisme ;
- score d'alea Inondation agregé par mecanisme dominant ;
- score de risque physique apres ajustement simple de vulnerabilite.

### Mecanismes

- `river_overflow`
- `surface_runoff`
- `groundwater_rise`

### Formule mecanisme

```text
0.45 * frequency
+ 0.35 * depth
+ 0.15 * dynamics
+ 0.05 * duration
```

### Regles clefs

- le score Inondation retient le maximum des mecanismes disponibles ;
- un mecanisme est significatif a partir de `40` ;
- une composante manquante n'est jamais remplacee par zero ;
- si le poids disponible est inferieur a `0.45`, le score du mecanisme devient indisponible ;
- le multiplicateur de vulnerabilite est borne entre `0.75` et `1.25`.

### Version de methodologie

- `FLOOD-MVP1-1.0.0`

### Version de donnees de demonstration Inondation

- `flood-demo-2026.06`

## Chaine RGA

- geocodage : IGN Geoplateforme
- source RGA : Georisques 2026
- couverture attendue : France metropolitaine hors ville de Paris
- couche preparee : `data/processed/rga_2026.parquet`

La classe officielle est conservee separement du score interne du demonstrateur.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
```

## Variables d'environnement

```bash
GEOCODING_PROVIDER=ign_geoplateforme
ENABLE_REAL_GEOCODING=true
GEOCODING_TIMEOUT_SECONDS=10
GEOCODING_MAX_RESULTS=5
GEOCODING_USER_AGENT=ClimateExposureMonitor/1.0
ENABLE_REAL_RGA=true
RGA_PROCESSED_PATH=data/processed/rga_2026.parquet
ENABLE_DAMAGE_MODEL=false
ENABLE_FUTURE_SCENARIOS=false
```

## Commandes pipeline Inondation

```bash
python -m climate_monitor.pipelines.flood.ingest --root-dir .
python -m climate_monitor.pipelines.flood.validate --root-dir .
python -m climate_monitor.pipelines.flood.standardize --root-dir .
python -m climate_monitor.pipelines.flood.score --root-dir . --data-version flood-demo-2026.06
python -m climate_monitor.pipelines.flood.publish --root-dir . --force
python -m climate_monitor.pipelines.flood.run --root-dir . --force
```

## Base spatiale Inondation

Sortie MVP :

```text
data/outputs/hazard_scores/hazard=flood/department=XX/part-000.parquet
data/outputs/hazard_scores/hazard=flood/manifest.json
```

### Schema principal

- `spatial_id`
- `department_code`
- `hazard_code`
- `mechanism_code`
- `hazard_score`
- `hazard_confidence_score`
- `frequency_score`
- `depth_score`
- `dynamics_score`
- `duration_score`
- `return_period_years`
- `depth_min_m`
- `depth_max_m`
- `source_name`
- `source_date`
- `source_class`
- `official_hazard_class`
- `methodology_version`
- `data_version`
- `config_version`

## Premiere utilisation

### Geocodage utilisateur

```bash
streamlit run app.py
```

Dans l'onglet Analyse :

1. choisir `Mode reel` ;
2. saisir une adresse ;
3. cliquer sur `Localiser l'adresse` ou `Analyser l'adresse`.

### Preparation RGA

```bash
python scripts/download_rga_data.py --department 31
python scripts/prepare_rga_data.py
```

## Tests et lint

```bash
pytest
ruff check .
```

## Confidentialite

- l'adresse saisie en mode reel est transmise uniquement au service IGN de geocodage ;
- aucun historique persistant des recherches n'est stocke par l'application ;
- aucune donnee sensible n'est enregistree dans les fixtures.

## Donnees encore simulees

- la base Inondation detaillee actuelle du depot ;
- les profils Inondation departementaux de demonstration utilises pour etendre
  la couverture en mode reel ;
- les aleas chaleur, secheresse, feux de foret et submersion marine ;
- les impacts bancaires qualitatifs ;
- les hypotheses de conversion internes.

## Limites

- pas de calibration sur historiques de dommages ;
- pas de calibration sur historiques de defaut bancaire ;
- aucune fonction de dommage ;
- aucun scenario climatique futur ;
- pas de LGD, ECL, IFRS 9 ou valorisation du collateral ;
- pas d'analyse portefeuille ;
- RGA hors ville de Paris selon la source selectionnee ;
- le module Inondation actuel repose sur une base locale synthetique versionnee pour le MVP.
