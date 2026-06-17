from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from climate_monitor.models import PhysicalRiskAssessment

COLOR_MAP = {
    "faible": "#AEC2D8",
    "modere": "#7FA0C4",
    "significatif": "#E29A79",
    "eleve": "#DC8056",
    "tres eleve": "#A84C2A",
    "non concerne": "#E7E6E6",
    "indisponible": "#E7E6E6",
}


def build_contribution_chart(assessment: PhysicalRiskAssessment) -> go.Figure:
    df = pd.DataFrame(
        [
            {
                "Alea": hazard.hazard_name,
                "Score": hazard.physical_risk_score or 0,
                "Niveau": hazard.qualitative_level,
            }
            for hazard in assessment.hazard_assessments
        ]
    ).sort_values("Score", ascending=True)
    fig = px.bar(
        df,
        x="Score",
        y="Alea",
        orientation="h",
        color="Niveau",
        color_discrete_map=COLOR_MAP,
        text="Score",
    )
    fig.update_layout(
        height=350,
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        xaxis_title="Contribution au score global",
        yaxis_title="",
    )
    return fig


def build_risk_confidence_matrix(assessment: PhysicalRiskAssessment) -> go.Figure:
    df = pd.DataFrame(
        [
            {
                "Alea": hazard.hazard_name,
                "Risque": (
                    hazard.physical_risk_score
                    if hazard.physical_risk_score is not None
                    else 0
                ),
                "Confiance": hazard.confidence_score,
                "Niveau": hazard.qualitative_level,
            }
            for hazard in assessment.hazard_assessments
        ]
    )
    fig = px.scatter(
        df,
        x="Confiance",
        y="Risque",
        color="Niveau",
        text="Alea",
        color_discrete_map=COLOR_MAP,
        range_x=[0, 100],
        range_y=[0, 100],
    )
    fig.update_traces(marker=dict(size=18, line=dict(width=1, color="#2C3446")))
    fig.add_hline(y=60, line_dash="dot", line_color="#DC8056")
    fig.add_vline(x=70, line_dash="dot", line_color="#39506C")
    fig.update_layout(
        height=360,
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis_title="Confiance",
        yaxis_title="Risque",
    )
    return fig
