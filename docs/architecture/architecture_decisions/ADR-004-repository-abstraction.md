# ADR-004 Keep a Spatial Repository Abstraction

Decision: encapsuler la jointure spatiale dans un repository.

Reason:

- limiter le couplage a DuckDB ;
- permettre une migration vers PostGIS ;
- faciliter les tests d'integration.
