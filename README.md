# Climate Exposure Monitor

Climate Exposure Monitor est un demonstrateur Streamlit de risque climatique physique a l'echelle d'un actif en France metropolitaine. Le MVP1 transforme une adresse en diagnostic visuel, explicable et documente pour des institutions financieres.

La phase 2 introduit une premiere chaine de donnees reelles :

- geocodage d'adresse via IGN Geoplateforme ;
- croisement local avec le zonage officiel 2026 de retrait-gonflement des argiles ;
- restitution hybride dans l'interface.

Les cinq autres aleas restent simules dans cette phase.

## Perimetre MVP1

- saisie ou selection d'une adresse ;
- geocodage encapsule via provider ;
- cartographie de l'actif ;
- evaluation de six aleas physiques ;
- score global et sous-scores ;
- score de confiance distinct ;
- explications des facteurs de risque ;
- traduction qualitative pour un preteur ;
- transparence sur les sources, les limites et les donnees simulees.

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
|   |-- geospatial/
|   |-- models/
|   |-- providers/
|   |-- scoring/
|   |-- services/
|   `-- ui/
|-- config/
|-- data/
|   |-- demo/
|   |-- raw/
|   `-- processed/
|-- scripts/
`-- tests/
```

## Modes de fonctionnement

### Mode demonstration

- aucune dependance reseau requise ;
- cinq adresses prechargees ;
- six aleas simules ou estimes ;
- parcours stable pour la demonstration commerciale.

### Mode reel

- saisie libre d'une adresse en France metropolitaine ;
- geocodage via IGN Geoplateforme ;
- interrogation d'une couche RGA 2026 preparee localement ;
- autres aleas toujours simules ;
- analyse hybride explicite dans l'interface.

## Donnees de demonstration

Le depot contient cinq cas locaux precharges :

- Paris : profil chaleur urbaine
- Lyon : profil inondation
- Toulouse : profil retrait-gonflement des argiles
- Marseille : profil feu de foret / chaleur / secheresse
- La Rochelle : profil submersion marine

Les adresses de demonstration, leurs coordonnees, les sous-scores, les explications et les metadonnees sont stockes localement dans `data/demo/demo_cases.json`.

## Scoring retenu

- Score par alea : `normalize((alea * exposition * vulnerabilite * adaptation) / 10000)`
- Score global : moyenne ponderee des aleas applicables
- Alea non applicable : exclu du calcul global, avec renormalisation des poids restants
- Niveaux de risque :
  - `0-19` faible
  - `20-39` modere
  - `40-59` significatif
  - `60-79` eleve
  - `80-100` tres eleve
- Score de confiance distinct, base sur geocodage, disponibilite des donnees, resolution, fraicheur, statut des donnees, information de vulnerabilite et couverture des aleas

## Chaine reelle RGA

- Source geocodage : IGN Geoplateforme, endpoint `https://data.geopf.fr/geocodage/search`
- Source RGA : Georisques, carte d'exposition au retrait-gonflement des argiles version 2026
- Reference officielle RGA : arrete du 9 janvier 2026
- Couverture RGA attendue : France metropolitaine hors ville de Paris
- Format brut attendu : Shapefile ou extraction WFS officielle
- Fichier applicatif prepare : `data/processed/rga_2026.parquet`

La classe officielle d'exposition est conservee separement du score interne du demonstrateur. La conversion en score `0-100` est une convention interne configurable dans `config/scoring.yml`.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
```

## Variables d'environnement

Copier `.env.example` puis ajuster si besoin :

```bash
GEOCODING_PROVIDER=ign_geoplateforme
ENABLE_REAL_GEOCODING=true
GEOCODING_TIMEOUT_SECONDS=10
GEOCODING_MAX_RESULTS=5
GEOCODING_USER_AGENT=ClimateExposureMonitor/1.0
ENABLE_REAL_RGA=true
RGA_PROCESSED_PATH=data/processed/rga_2026.parquet
```

Le geocodage IGN ne requiert pas de cle API dans la configuration actuelle du MVP.

## Premiere utilisation avec donnees reelles

1. Installer le projet :

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
```

2. Recuperer la donnee RGA officielle.

Option automatique partielle, par departement, via le service WFS officiel :

```bash
python scripts/download_rga_data.py --department 31
```

Option manuelle guidee :

```bash
python scripts/download_rga_data.py
```

3. Preparer la couche locale :

```bash
python scripts/prepare_rga_data.py
```

Si le champ de classe officielle n'est pas detecte automatiquement :

```bash
python scripts/prepare_rga_data.py --class-column NIVEAU
```

4. Configurer l'environnement si necessaire, notamment `RGA_PROCESSED_PATH`.

5. Lancer Streamlit :

```bash
streamlit run app.py
```

6. Tester une adresse reelle en `Mode reel`.

## Geocodage et confidentialite

Le demonstrateur conserve un geocodeur local pour le mode demonstration.
En mode reel, l'adresse saisie est transmise uniquement au fournisseur de geocodage IGN pour obtenir :

- l'adresse normalisee ;
- les coordonnees ;
- la precision de geocodage ;
- le score de pertinence ;
- certaines informations administratives utiles.

Aucun historique persistant des recherches n'est stocke par l'application.

## Tests et lint

```bash
pytest
ruff check .
```

## Donnees simulees

Les elements suivants sont simules dans cette phase :

- les cinq aleas hors retrait-gonflement des argiles ;
- une partie des zones de risque affichees sur la carte ;
- les impacts bancaires qualitatifs ;
- les hypotheses de conversion entre classe officielle RGA et score interne.

Les elements suivants peuvent etre reels lorsque la configuration et les fichiers locaux sont presents :

- le geocodage IGN ;
- la classe officielle RGA 2026 ;
- le polygone RGA local associe au point geocode.

## Limites du MVP1

- pas de calibration sur historiques de dommages ;
- pas de calibration sur historiques de defaut bancaire ;
- pas de LGD, ECL, IFRS 9 ou valorisation du collateral ;
- pas de projections 2030, 2050, 2100 ;
- pas d'analyse portefeuille ;
- couverture RGA hors ville de Paris selon la source selectionnee ;
- absence de couverture ou fichier RGA indisponible non convertie en risque faible ;
- autres aleas encore simules ;
- performances dependantes de la preparation locale de la couche RGA.
