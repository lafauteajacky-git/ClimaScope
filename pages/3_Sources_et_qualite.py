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
        <p>Le demonstrateur combine maintenant un geocodage reel IGN,
        une chaine locale officielle RGA 2026 lorsque la couche preparee
        est disponible, un module Inondation pre-calcule localement,
        et quatre autres aleas encore simules pour conserver
        un parcours complet de demonstration.</p>
        <p>Le statut des donnees doit etre lu alea par alea.
        Une analyse hybride n'est pas une analyse integralement reelle.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
