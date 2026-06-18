from __future__ import annotations

from pathlib import Path

import streamlit as st

from climate_monitor.models import AssetCharacteristics
from climate_monitor.ui.components import (
    apply_global_styles,
    render_flood_detail_section,
    render_hazard_card,
    render_summary_banner,
    render_warning_box,
)

ROOT_DIR = Path(__file__).resolve().parents[1]


@st.cache_resource(show_spinner=False)
def get_assessment_service():
    from climate_monitor.services.assessment import AssessmentService

    return AssessmentService(ROOT_DIR)

st.set_page_config(page_title="Analyse d'une adresse", layout="wide")
apply_global_styles()
service = get_assessment_service()

st.title("Analyse d'une adresse")
render_warning_box()

input_mode = st.radio(
    "Mode d'analyse",
    options=["Mode demonstration", "Mode reel"],
    horizontal=True,
)

if input_mode == "Mode demonstration":
    st.caption("Mode demonstration - fonctionnement hors ligne avec donnees simulees.")
else:
    st.caption(
        "Mode reel - geocodage IGN, RGA officiel local lorsqu'il est disponible, "
        "et module Inondation detaille ou departemental simule selon la couverture locale. "
        "Les autres aleas restent simules dans cette phase."
    )

left, right = st.columns([1.05, 0.95], gap="large")

with left:
    if input_mode == "Mode demonstration":
        selected_address = st.selectbox(
            "Choisir un cas de demonstration",
            service.list_demo_addresses(),
        )
        address_value = selected_address
        mode = "demo"
    else:
        address_value = st.text_input(
            "Adresse en France metropolitaine",
            placeholder="10 rue de la Paix, 75002 Paris",
        )
        mode = "real"

    with st.expander("Informations facultatives sur l'actif"):
        asset_type = st.text_input("Type d'actif", placeholder="Immeuble de bureaux")
        usage = st.selectbox(
            "Usage",
            ["Non renseigne", "residentiel", "tertiaire", "commercial", "industriel"],
        )
        construction_year_input = st.text_input(
            "Annee approximative de construction",
            placeholder="ex. 1998",
        )
        basement_present = st.selectbox("Presence d'un sous-sol", ["Non renseigne", "Oui", "Non"])
        floor_count_input = st.text_input(
            "Nombre d'etages",
            placeholder="ex. 6",
        )
        flood_protection = st.selectbox(
            "Mesures anti-inondation", ["Non renseigne", "Oui", "Non"]
        )
        cooling_system = st.selectbox(
            "Systeme de refroidissement", ["Non renseigne", "Oui", "Non"]
        )
        approximate_value_eur = st.number_input(
            "Valeur approximative de l'actif (EUR, informatif)",
            min_value=0.0,
            value=0.0,
            step=100000.0,
        )

    if mode == "real":
        geocode_only = st.button(
            "Localiser l'adresse",
            use_container_width=True,
        )
    else:
        geocode_only = False
    analyze = st.button("Analyser l'adresse", type="primary", use_container_width=True)

with right:
    st.markdown(
        """
        <div class="auria-card">
            <h3>Cadre de lecture</h3>
            <p>Risque physique = alea x exposition x vulnerabilite.</p>
            <p>Les ponderations du score global sont des hypotheses
            de demonstration stockees en YAML.</p>
            <p>Les aleas non applicables sont exclus du calcul global
            et les ponderations restantes sont renormalisees.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def to_optional_bool(value: str) -> bool | None:
    if value == "Oui":
        return True
    if value == "Non":
        return False
    return None


def to_optional_int(value: str) -> int | None:
    stripped = value.strip()
    if not stripped:
        return None
    if not stripped.isdigit():
        raise ValueError(
            "Les champs annee de construction et nombre d'etages "
            "doivent etre numeriques."
        )
    return int(stripped)


if analyze:
    try:
        asset = AssetCharacteristics(
            asset_type=asset_type or None,
            usage=None if usage == "Non renseigne" else usage,
            construction_year=to_optional_int(construction_year_input),
            basement_present=to_optional_bool(basement_present),
            floor_count=to_optional_int(floor_count_input),
            flood_protection=to_optional_bool(flood_protection),
            cooling_system=to_optional_bool(cooling_system),
            approximate_value_eur=approximate_value_eur or None,
        )
        assessment = service.assess(address_value, mode, asset)
        st.session_state["latest_geocoded_address"] = assessment.address
        st.session_state["latest_assessment"] = assessment
    except ValueError as exc:
        st.error(str(exc))
        st.session_state["latest_assessment"] = None
    except Exception:
        st.error(
            "L'analyse n'a pas pu etre finalisee dans cet environnement. "
            "Le journal technique contient le detail de l'erreur, mais l'application "
            "continue de fonctionner. Reessayez ou utilisez temporairement un autre cas."
        )
        st.session_state["latest_assessment"] = None

if geocode_only:
    try:
        ok, message, geocoded = service.geocode(address_value, mode)
    except Exception:
        ok, message, geocoded = (
            False,
            "Le geocodage n'a pas pu etre finalise dans cet environnement pour le moment.",
            None,
        )
    if ok and geocoded is not None:
        st.session_state["latest_geocoded_address"] = geocoded
        st.session_state["latest_assessment"] = None
        st.success(message)
    else:
        st.session_state["latest_geocoded_address"] = None
        st.error(message)

geocoded_address = st.session_state.get("latest_geocoded_address")
assessment = st.session_state.get("latest_assessment")

if mode == "real" and geocoded_address:
    st.subheader("Localisation de l'adresse")
    geo_col, map_col = st.columns([0.8, 1.2], gap="large")
    with geo_col:
        geocoding_lines = [
            "<div class='auria-card'>",
            "<h3>Resultat du geocodage</h3>",
            "<div><strong>Adresse normalisee :</strong> "
            f"{geocoded_address.normalized_address}</div>",
        ]
        if geocoded_address.city:
            geocoding_lines.append(f"<div><strong>Commune :</strong> {geocoded_address.city}</div>")
        if geocoded_address.postcode:
            geocoding_lines.append(
                f"<div><strong>Code postal :</strong> {geocoded_address.postcode}</div>"
            )
        geocoding_lines.append(
            "<div><strong>Coordonnees :</strong> "
            f"{geocoded_address.latitude:.5f}, {geocoded_address.longitude:.5f}</div>"
        )
        geocoding_lines.append(
            f"<div><strong>Precision :</strong> {geocoded_address.precision}</div>"
        )
        geocoding_lines.append(
            f"<div><strong>Fournisseur :</strong> {geocoded_address.provider}</div>"
        )
        if geocoded_address.result_score is not None:
            geocoding_lines.append(
                "<div><strong>Score de pertinence :</strong> "
                f"{geocoded_address.result_score}/100</div>"
            )
        geocoding_lines.append("</div>")
        st.markdown("".join(geocoding_lines), unsafe_allow_html=True)
    with map_col:
        from climate_monitor.ui.map import build_geocoded_address_map

        st.pydeck_chart(build_geocoded_address_map(geocoded_address), use_container_width=True)
        st.caption("Cette carte correspond uniquement au point geocode saisi par l'utilisateur.")

if assessment:
    render_summary_banner(assessment)
    flood_hazard = next(
        (hazard for hazard in assessment.hazard_assessments if hazard.hazard_id == "flood"),
        None,
    )
    if flood_hazard is not None:
        st.subheader("Module Inondation")
        render_flood_detail_section(flood_hazard)

    with st.expander("Details du geocodage"):
        st.write(f"Adresse normalisee : {assessment.address.normalized_address}")
        if assessment.address.city:
            st.write(f"Commune : {assessment.address.city}")
        if assessment.address.postcode:
            st.write(f"Code postal : {assessment.address.postcode}")
        st.write(
            f"Coordonnees : {assessment.address.latitude:.5f}, "
            f"{assessment.address.longitude:.5f}"
        )
        st.write(f"Precision : {assessment.address.precision}")
        st.write(f"Fournisseur : {assessment.address.provider}")
        if assessment.address.result_score is not None:
            st.write(f"Score de pertinence : {assessment.address.result_score}/100")
        if assessment.address.consulted_at is not None:
            st.write(f"Date de consultation : {assessment.address.consulted_at.isoformat()}")

    map_col, side_col = st.columns([1.2, 0.8], gap="large")
    with map_col:
        from climate_monitor.ui.map import build_map

        st.subheader("Carte de localisation et couches de risque")
        applicable_hazard_ids = [hazard.hazard_id for hazard in assessment.hazard_assessments]
        visible_hazards = st.multiselect(
            "Activer ou desactiver les couches",
            options=applicable_hazard_ids,
            default=applicable_hazard_ids,
            format_func=lambda hazard_id: next(
                hazard.hazard_name
                for hazard in assessment.hazard_assessments
                if hazard.hazard_id == hazard_id
            ),
        )
        st.pydeck_chart(build_map(assessment, visible_hazards), use_container_width=True)
        st.caption(
            "Le marqueur localise l'actif. En mode reel, le polygone RGA correspond au zonage "
            "officiel local lorsqu'il est disponible ; le module Inondation utilise soit une "
            "base locale detaillee, soit un profil departemental simule selon la couverture."
        )

    with side_col:
        st.subheader("Principaux facteurs")
        st.markdown('<div class="auria-card">', unsafe_allow_html=True)
        for item in assessment.top_risk_factors:
            st.markdown(f"- {item}")
        st.markdown("</div>", unsafe_allow_html=True)

        st.subheader("Impacts bancaires qualitatifs")
        st.markdown('<div class="auria-card">', unsafe_allow_html=True)
        for item in assessment.banking_impacts:
            st.markdown(f"- {item}")
        st.markdown("</div>", unsafe_allow_html=True)

    st.subheader("Scores par alea")
    cols = st.columns(3, gap="medium")
    for index, hazard in enumerate(assessment.hazard_assessments):
        with cols[index % 3]:
            render_hazard_card(hazard)

    chart_col, matrix_col = st.columns(2, gap="large")
    with chart_col:
        from climate_monitor.ui.charts import build_contribution_chart

        st.subheader("Contribution des aleas")
        st.plotly_chart(build_contribution_chart(assessment), use_container_width=True)
    with matrix_col:
        from climate_monitor.ui.charts import build_risk_confidence_matrix

        st.subheader("Matrice risque / confiance")
        st.plotly_chart(build_risk_confidence_matrix(assessment), use_container_width=True)

    st.subheader("Donnees manquantes et limites")
    lim1, lim2 = st.columns(2, gap="large")
    with lim1:
        st.markdown('<div class="auria-card">', unsafe_allow_html=True)
        st.markdown("**Donnees manquantes**")
        if assessment.missing_data:
            for item in assessment.missing_data:
                st.markdown(f"- {item}")
        else:
            st.markdown("- aucune donnee manquante critique identifiee")
        st.markdown("</div>", unsafe_allow_html=True)
    with lim2:
        st.markdown(
            """
            <div class="auria-card">
                <strong>Limites de l'analyse</strong>
                <ul>
                    <li>donnees partiellement simulees pour le MVP1 ;</li>
                    <li>pas de calibration sur historiques de dommages ou de defaut ;</li>
                    <li>pas de modelisation financiere du collateral ;</li>
                    <li>adresse libre soumise a la disponibilite
                    d'un geocodeur externe si active.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )
