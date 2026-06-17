# Flood Scoring Pipeline

## Steps

```text
fixture ou source brute
-> ingest
-> validate
-> standardize
-> score
-> quality_report
-> publish
```

## Guarantees

- pipeline relancable ;
- refus d'ecrasement silencieux ;
- sortie versionnee ;
- manifeste JSON ;
- tests sans acces Internet.
