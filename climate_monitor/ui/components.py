from __future__ import annotations

import streamlit as st

from climate_monitor.models import HazardAssessment, PhysicalRiskAssessment

from .styles import CUSTOM_CSS


def apply_global_styles() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_warning_box() -> None:
    st.markdown(
        """
        <div class="auria-warning">
            <strong>Climate Exposure Monitor est un demonstrateur exploratoire.</strong>
            Les scores presentes ne constituent ni une notation reglementaire,
            ni une expertise immobiliere, assurantielle ou technique.
            Les ponderations du MVP sont des hypotheses de demonstration
            et certaines donnees peuvent etre simulees.
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(
        "Le score n'est pas calibre sur des historiques de dommages ni de defaut bancaire, "
        "ne constitue pas une decision de credit, et une donnee manquante "
        "ne signifie pas une absence de risque. "
        "Le score de confiance doit etre interprete separement du score de risque."
    )


def render_summary_banner(assessment: PhysicalRiskAssessment) -> None:
    counts = assessment.data_status_counts or {}
    counts_line = (
        f"{counts.get('reelle', 0)} reel(s) | "
        f"{counts.get('estimee', 0)} estime(s) | "
        f"{counts.get('simulee', 0)} simule(s) | "
        f"{counts.get('indisponible', 0)} indisponible(s)"
    )
    st.markdown(
        f"""
        <div class="auria-banner">
            <h2 style="color:white; margin-top:0;">{assessment.address.normalized_address}</h2>
            <div>
                <strong>Score global :</strong>
                {assessment.global_score}/100 ({assessment.global_level})
            </div>
            <div>
                <strong>Score de confiance :</strong>
                {assessment.confidence_score}/100 ({assessment.confidence_level})
            </div>
            <div><strong>Precision geographique :</strong> {assessment.address.precision}</div>
            <div><strong>Date d'analyse :</strong> {assessment.analysis_date.isoformat()}</div>
            <div><strong>Statut des donnees :</strong> {assessment.data_status_summary}</div>
            <div><strong>Synthese des statuts :</strong> {counts_line}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hazard_card(hazard: HazardAssessment) -> None:
    if not hazard.applicable:
        score_text = "Non concerne"
    elif hazard.physical_risk_score is None:
        score_text = "Indisponible"
    else:
        score_text = f"{hazard.physical_risk_score}/100"

    source_details = ""
    if hazard.source_exposure_label:
        source_details += (
            f"<div style='margin-top:0.5rem;'><strong>Classe officielle :</strong> "
            f"{hazard.source_exposure_label}</div>"
        )
    if hazard.data_unavailable_reason:
        source_details += (
            f"<div style='margin-top:0.5rem;'><strong>Motif :</strong> "
            f"{hazard.data_unavailable_reason}</div>"
        )
    st.markdown(
        f"""
        <div class="auria-kpi">
            <div class="auria-kpi-title">{hazard.hazard_name}</div>
            <div class="auria-kpi-score">{score_text}</div>
            <div>
                <span class="auria-pill">{hazard.qualitative_level}</span>
                <span class="auria-pill">{hazard.confidence_score}/100 confiance</span>
            </div>
            <div style="margin-top:0.5rem;">
                <strong>Statut :</strong> {hazard.data_status}
                |
                <strong>Disponibilite :</strong> {hazard.availability}
            </div>
            {source_details}
            <div style="margin-top:0.5rem;">
                <strong>Source :</strong> {hazard.source_metadata.source_name}
            </div>
            <div style="margin-top:0.5rem; font-size:0.92rem;">{hazard.explanation}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
