# Climate Exposure Monitor

Climate Exposure Monitor est un demonstrateur Streamlit de risque climatique physique a l'echelle d'un actif en France metropolitaine. Le MVP1 transforme une adresse en diagnostic visuel, explicable et documente pour des institutions financieres.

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
├── app.py
├── pages/
├── climate_monitor/
│   ├── models/
│   ├── providers/
│   ├── scoring/
│   ├── services/
│   └── ui/
├── config/
├── data/demo/
└── tests/
```

## Donnees de demonstration

Le depot contient cinq cas locaux precharges :

- Paris : profil chaleur urbaine
- Lyon : profil inondation
- Toulouse : profil retrait-gonflement des argiles
- Marseille : profil feu de foret / chaleur / secheresse
- La Rochelle : profil submersion marine

Toutes les couches d'aleas et zones cartographiques du MVP1 sont simulees ou estimees a des fins de demonstration. Les adresses de demonstration, leurs coordonnees, les sous-scores, les explications et les metadonnees sont stockes localement dans `data/demo/demo_cases.json`.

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

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
```

## Lancement

```bash
streamlit run app.py
```

## Geocodage

Le demonstrateur fonctionne sans API grace au geocodeur local des cinq cas de demonstration.

Pour activer un geocodage externe optionnel via BAN :

```bash
set USE_BAN_GEOCODER=true
streamlit run app.py
```

## Tests et lint

```bash
pytest
ruff check .
```

## Donnees simulees

Les elements suivants sont simules pour le MVP1 :

- les scores d'alea, d'exposition et de vulnerabilite ;
- les zones de risque affichees sur la carte ;
- les metadonnees de resolution et de confiance ;
- les impacts bancaires qualitatifs ;
- une partie de la logique de geocodage hors BAN.

## Limites du MVP1

- pas de calibration sur historiques de dommages ;
- pas de calibration sur historiques de defaut bancaire ;
- pas de LGD, ECL, IFRS 9 ou valorisation du collatéral ;
- pas de projections 2030, 2050, 2100 ;
- pas d'analyse portefeuille ;
- donnees locales demonstratives et partiellement simulees ;
- geocodage libre dependant d'un provider externe optionnel.

