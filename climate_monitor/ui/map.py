from __future__ import annotations

import pandas as pd
import pydeck as pdk

from climate_monitor.models import GeocodedAddress, PhysicalRiskAssessment

HAZARD_COLORS = {
    "flood": [220, 128, 86, 110],
    "clay_shrink_swell": [174, 194, 216, 120],
    "extreme_heat": [226, 154, 121, 150],
    "drought": [169, 130, 96, 120],
    "wildfire": [168, 76, 42, 145],
    "coastal_flooding": [57, 80, 108, 130],
}


def build_geocoded_address_map(address: GeocodedAddress) -> pdk.Deck:
    point_df = pd.DataFrame(
        [
            {
                "name": address.normalized_address,
                "lat": address.latitude,
                "lon": address.longitude,
                "label": address.normalized_address,
            }
        ]
    )
    layer = pdk.Layer(
        "ScatterplotLayer",
        data=point_df,
        get_position="[lon, lat]",
        get_radius=90,
        get_fill_color=[44, 52, 70, 240],
        pickable=True,
    )
    view_state = pdk.ViewState(
        latitude=address.latitude,
        longitude=address.longitude,
        zoom=14,
        pitch=0,
    )
    return pdk.Deck(
        layers=[layer],
        initial_view_state=view_state,
        map_style="light",
        tooltip={"text": "{label}"},
    )


def build_map(assessment: PhysicalRiskAssessment, visible_layers: list[str]) -> pdk.Deck:
    point_df = pd.DataFrame(
        [
            {
                "name": assessment.address.normalized_address,
                "lat": assessment.address.latitude,
                "lon": assessment.address.longitude,
                "label": assessment.address.normalized_address,
            }
        ]
    )

    layers: list[pdk.Layer] = [
        pdk.Layer(
            "ScatterplotLayer",
            data=point_df,
            get_position="[lon, lat]",
            get_radius=70,
            get_fill_color=[44, 52, 70, 240],
            pickable=True,
        )
    ]

    for hazard in assessment.hazard_assessments:
        if hazard.hazard_id not in visible_layers or not hazard.applicable:
            continue
        if hazard.map_geometry is not None:
            layers.append(
                pdk.Layer(
                    "GeoJsonLayer",
                    data=hazard.map_geometry,
                    opacity=0.35,
                    stroked=True,
                    filled=True,
                    extruded=False,
                    wireframe=False,
                    get_fill_color=HAZARD_COLORS.get(hazard.hazard_id, [174, 194, 216, 120]),
                    get_line_color=[44, 52, 70, 180],
                    line_width_min_pixels=2,
                    pickable=True,
                )
            )
        df = pd.DataFrame(
            [
                {
                    "lat": assessment.address.latitude,
                    "lon": assessment.address.longitude,
                    "radius": 250 + int((hazard.physical_risk_score or 0) * 3),
                    "label": f"{hazard.hazard_name} - {hazard.qualitative_level}",
                }
            ]
        )
        layers.append(
            pdk.Layer(
                "ScatterplotLayer",
                data=df,
                get_position="[lon, lat]",
                get_radius="radius",
                get_fill_color=HAZARD_COLORS.get(hazard.hazard_id, [226, 154, 121, 100]),
                stroked=True,
                get_line_color=[44, 52, 70, 160],
                line_width_min_pixels=1,
                pickable=True,
            )
        )

    view_state = pdk.ViewState(
        latitude=assessment.address.latitude,
        longitude=assessment.address.longitude,
        zoom=11,
        pitch=0,
    )
    return pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_style="light",
        tooltip={"text": "{label}"},
    )
