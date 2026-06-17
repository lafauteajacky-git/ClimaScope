# AGENTS

## Scope
This repository contains the MVP1 of Climate Exposure Monitor, a Streamlit demonstrator focused strictly on physical climate risk at asset level in metropolitan France.

## Working rules
- Keep business logic outside Streamlit pages.
- Providers must return standardized Pydantic models.
- All scoring rules must remain configurable through YAML files.
- Treat missing information explicitly; never interpret missing data as absence of risk.
- Mark simulated data clearly in the UI and documentation.

## Code conventions
- Python 3.12.
- Favor small, testable functions.
- Keep UI copy professional, explicit, and suited for financial institutions.
- Do not introduce secrets into the repository.

