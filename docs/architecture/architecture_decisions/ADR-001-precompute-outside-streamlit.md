# ADR-001 Precompute Flood Hazard Outside Streamlit

Decision: le score Inondation est calcule hors Streamlit puis interroge runtime.

Reason:

- eviter les traitements lourds en session ;
- rendre le module testable et idempotent ;
- preparer une migration future vers des sources plus riches.
