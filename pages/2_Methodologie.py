from __future__ import annotations

from pathlib import Path

import streamlit as st

from climate_monitor.services.config import load_yaml
from climate_monitor.ui.components import apply_global_styles, render_warning_box

ROOT_DIR = Path(__file__).resolve().parents[1]
scoring_config = load_yaml(ROOT_DIR / "config" / "scoring.yml")

st.set_page_config(page_title="Methodologie", layout="wide")
apply_global_styles()

st.title("Methodologie")
render_warning_box()

st.markdown(
    """
    <div class="auria-card">
        <h3>Cadre conceptuel</h3>
        <p>Le MVP1 applique une logique simple et explicable :
        <strong>Risque physique = alea x exposition x vulnerabilite</strong>.</p>
        <p>Les mesures d'adaptation peuvent reduire la vulnerabilite
        via un facteur multiplicatif.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

col1, col2 = st.columns(2, gap="large")
with col1:
    st.markdown(
        """
        <div class="auria-card">
            <h3>Score par alea</h3>
            <p>Chaque alea est note sur 100.
            Le moteur combine un score d'alea, un score d'exposition,
            un score de vulnerabilite et un facteur d'adaptation,
            puis normalise le resultat entre 0 et 100.</p>
            <pre>score_alea = normalize(
    (alea * exposition * vulnerabilite * adaptation) / 10000
)</pre>
            <p>La formule est separee de l'interface Streamlit
            et couverte par des tests unitaires.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
with col2:
    st.markdown(
        """
        <div class="auria-card">
            <h3>Traitement des donnees manquantes</h3>
            <p>Les informations de vulnerabilite facultatives
            sont traitees avec une valeur neutre documentee.
            Leur absence ne reduit pas artificiellement le risque ;
            elle baisse le score de confiance et est signalee a l'utilisateur.</p>
            <p>Un alea non applicable, comme la submersion marine
            loin du littoral, est affiche comme <strong>Non concerne</strong>
            et exclu de l'aggregation globale.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.subheader("Ponderations du score global")
weights = scoring_config["hazard_weights"]
st.json(weights)
st.caption("Ces ponderations sont des hypotheses de demonstration pour le MVP1.")

st.subheader("Module Inondation")
st.markdown(
    """
    <div class="auria-card">
        <p>Le module Inondation pre-calcule hors Streamlit trois mecanismes :
        debordement de cours d'eau, ruissellement et remontee de nappe.</p>
        <p>Chaque mecanisme combine frequence, hauteur, dynamique et duree.
        Le score d'alea Inondation retient ensuite le mecanisme dominant,
        puis un multiplicateur simple de vulnerabilite est applique a l'actif.</p>
        <p>Une composante manquante n'est jamais remplacee par zero ;
        les ponderations disponibles sont renormalisees et la confiance baisse.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.subheader("RGA officiel et score interne")
st.markdown(
    """
    <div class="auria-card">
        <p>En phase 2, le retrait-gonflement des argiles peut provenir d'un
        <strong>zonage officiel Georisques 2026</strong>. La classe source
        reste affichee telle quelle lorsqu'elle est disponible.</p>
        <p>Sa conversion vers un score sur 100 est une
        <strong>convention interne au demonstrateur</strong>
        et ne constitue ni une classe reglementaire ni une notation officielle.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.json(scoring_config["rga"]["source_classes"])

st.subheader("Classes qualitatives")
st.table(scoring_config["qualitative_levels"])

st.subheader("Score de confiance")
st.markdown(
    """
    <div class="auria-card">
        <p>Le score de confiance est distinct du score de risque.
        Il combine la precision du geocodage, la disponibilite des donnees,
        la resolution spatiale, la fraicheur de l'information,
        le statut reel/estime/simule, la qualite des informations
        de vulnerabilite et le nombre d'aleas applicables renseignes.</p>
        <p>Il n'est jamais ajoute ni soustrait au score de risque.</p>
        <p>Une absence de couverture RGA ou un geocodage indisponible
        degrade la confiance sans etre converti en risque faible.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.table(scoring_config["confidence_levels"])
