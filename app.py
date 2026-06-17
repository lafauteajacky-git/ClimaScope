from __future__ import annotations

import streamlit as st

from climate_monitor.ui.components import apply_global_styles, render_warning_box

st.set_page_config(
    page_title="Climate Exposure Monitor",
    page_icon="CEM",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_global_styles()

st.title("Climate Exposure Monitor")
st.subheader("MVP1 - Analyse du risque physique a l'echelle d'un actif")

st.markdown(
    """
    Climate Exposure Monitor transforme une adresse en diagnostic geospatial du risque
    climatique physique et en elements d'aide a la decision pour
    les institutions financieres.
    """
)

col1, col2 = st.columns([1.15, 0.85], gap="large")
with col1:
    st.markdown(
        """
        <div class="auria-card">
            <h3>Perimetre du MVP</h3>
            <p>Le demonstrateur couvre la saisie d'une adresse,
            son geocodage, la visualisation cartographique,
            l'evaluation de six aleas climatiques physiques,
            un score global, des sous-scores explicables,
            un score de confiance et une traduction qualitative
            pour les equipes risques, credit et ESG.</p>
            <p><strong>Aleas couverts :</strong>
            Inondation, retrait-gonflement des argiles,
            chaleur extreme, secheresse, feux de foret
            et submersion marine.</p>
            <p><strong>Cas d'usage bancaires :</strong>
            screening d'actifs, due diligence credit,
            priorisation d'expertises complementaires,
            lecture qualitative du collatéral
            et de l'assurabilite.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.page_link("pages/1_Analyse.py", label="Acceder a l'analyse d'une adresse")

with col2:
    st.markdown(
        """
        <div class="auria-card">
            <h3>Parcours de demonstration</h3>
            <p>1. Choisir une adresse de demonstration ou saisir une adresse.</p>
            <p>2. Lancer l'analyse en moins de deux minutes.</p>
            <p>3. Lire le score global, les aleas dominants,
            la confiance et les impacts bancaires.</p>
            <p>4. Consulter la methodologie et la qualite des donnees.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

render_warning_box()
