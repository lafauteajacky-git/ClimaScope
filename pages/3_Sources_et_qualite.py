from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from climate_monitor.services.config import load_yaml
from climate_monitor.ui.components import apply_global_styles, render_warning_box

ROOT_DIR = Path(__file__).resolve().parents[1]
source_config = load_yaml(ROOT_DIR / "config" / "data_sources.yml")

st.set_page_config(page_title="Sources et qualite", layout="wide")
apply_global_styles()

st.title("Sources et qualite des donnees")
render_warning_box()

records = []
for hazard_id, payload in source_config["sources"].items():
    records.append(
        {
            "Alea": hazard_id,
            "Indicateur": payload["indicator"],
            "Source": payload["source"],
            "Statut": payload["status"],
            "Date de reference": payload["reference_date"],
            "Resolution": payload["resolution"],
            "Disponibilite": payload["availability"],
            "Niveau de confiance": payload["confidence"],
            "Commentaire": payload["comment"],
        }
    )

st.dataframe(pd.DataFrame(records), use_container_width=True, hide_index=True)

st.markdown(
    """
    <div class="auria-card">
        <h3>Lecture recommande</h3>
        <p>Le MVP1 repose sur des donnees locales demonstratives
        afin de garantir un fonctionnement immediat sans cle API
        et sans dependance a un service externe.
        Cette architecture permet de substituer progressivement
        des sources officielles ou proprietaires
        sans modifier l'interface utilisateur.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
