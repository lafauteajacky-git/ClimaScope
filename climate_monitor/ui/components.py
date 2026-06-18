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
    card_html = (
        '<div class="auria-kpi">'
        f'<div class="auria-kpi-title">{hazard.hazard_name}</div>'
        f'<div class="auria-kpi-score">{score_text}</div>'
        "<div>"
        f'<span class="auria-pill">{hazard.qualitative_level}</span>'
        f'<span class="auria-pill">{hazard.confidence_score}/100 confiance</span>'
        "</div>"
        "<div style='margin-top:0.5rem;'>"
        f"<strong>Statut :</strong> {hazard.data_status} | "
        f"<strong>Disponibilite :</strong> {hazard.availability}"
        "</div>"
        f"{source_details}"
        "<div style='margin-top:0.5rem;'>"
        f"<strong>Source :</strong> {hazard.source_metadata.source_name}"
        "</div>"
        f"<div style='margin-top:0.5rem; font-size:0.92rem;'>{hazard.explanation}</div>"
        "</div>"
    )
    st.markdown(card_html, unsafe_allow_html=True)


def render_flood_detail_section(hazard: HazardAssessment) -> None:
    details = hazard.details or {}
    if hazard.hazard_id != "flood" or not details:
        return

    metric_cols = st.columns(4)
    metric_cols[0].metric("Score Inondation", hazard.physical_risk_score or "Indisponible")
    metric_cols[1].metric("Score d'alea", details.get("flood_hazard_score") or "Indisponible")
    metric_cols[2].metric(
        "Confiance",
        details.get("risk_confidence_score") or hazard.confidence_score,
    )
    metric_cols[3].metric(
        "Mecanisme dominant",
        details.get("dominant_mechanism") or "Indisponible",
    )

    if details.get("coverage_model") == "department_profile":
        st.caption(
            "Couverture etendue de demonstration : profil Inondation departemental simule, "
            "utilise en l'absence de base locale detaillee."
        )

    st.markdown(
        f"**Formule** : score d'alea pre-calcule "
        f"({details.get('flood_hazard_score', 'n/a')}) x multiplicateur de vulnerabilite "
        f"({details.get('vulnerability_multiplier', 'n/a')}) = "
        f"{hazard.physical_risk_score or 'Indisponible'}"
    )
    st.caption(
        "Le score interne du demonstrateur ne constitue pas une classe reglementaire "
        "et aucune fonction de dommage n'est appliquee."
    )

    mechanisms = details.get("mechanisms") or {}
    if mechanisms:
        import pandas as pd

        rows = []
        for mechanism_code, payload in mechanisms.items():
            rows.append(
                {
                    "Mecanisme": mechanism_code,
                    "Score": payload.get("hazard_score"),
                    "Frequence": payload.get("frequency_score"),
                    "Hauteur": payload.get("depth_score"),
                    "Dynamique": payload.get("dynamics_score"),
                    "Duree": payload.get("duration_score"),
                    "Periode de retour": payload.get("return_period_years"),
                    "Source": payload.get("source_name"),
                    "Confiance": payload.get("confidence_score"),
                    "Couverture": payload.get("coverage_status"),
                }
            )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    vulnerability_details = details.get("vulnerability_details") or {}
    if vulnerability_details:
        st.markdown("**Ajustement de vulnerabilite**")
        for label, value in vulnerability_details.items():
            if (
                isinstance(value, (int, float))
                and label not in {"base_multiplier", "final_multiplier"}
            ):
                st.markdown(f"- `{label}` : {value:+.2f}")
            else:
                st.markdown(f"- `{label}` : {value}")

    recommendations = details.get("recommendations") or []
    if recommendations:
        st.markdown("**Due diligence recommandee**")
        for item in recommendations:
            st.markdown(f"- {item}")

    limitations = details.get("limitations") or []
    if limitations:
        st.markdown("**Limites du module Inondation**")
        for item in limitations:
            st.markdown(f"- {item}")
