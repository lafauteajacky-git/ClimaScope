from __future__ import annotations

from climate_monitor.models import HazardAssessment


def build_banking_impacts(hazard_assessments: list[HazardAssessment]) -> list[str]:
    impacts: list[str] = []

    for hazard in hazard_assessments:
        score = hazard.physical_risk_score or 0
        if not hazard.applicable or score < 40:
            continue

        if hazard.hazard_id == "flood":
            impacts.append(
                "Verifier l'assurance inondation, les niveaux bas et les dispositifs de protection."
            )
        elif hazard.hazard_id == "clay_shrink_swell":
            impacts.append(
                "Examiner le risque de fissuration, "
                "l'historique de sinistres et les couts de reparation."
            )
        elif hazard.hazard_id == "extreme_heat":
            impacts.append(
                "Evaluer le confort d'usage, la productivite "
                "et la hausse potentielle des besoins de refroidissement."
            )
        elif hazard.hazard_id == "drought":
            impacts.append(
                "Considerer la pression sur la ressource en eau "
                "et le besoin de mesures d'adaptation."
            )
        elif hazard.hazard_id == "wildfire":
            impacts.append(
                "Analyser la continuite d'activite, l'assurabilite "
                "et les dispositifs de prevention incendie."
            )
        elif hazard.hazard_id == "coastal_flooding":
            impacts.append(
                "Approfondir la localisation littorale, l'assurabilite "
                "et la protection des equipements critiques."
            )

    if not impacts:
        impacts.append(
            "Aucun alea ne ressort a un niveau significatif ; "
            "confirmer toutefois les informations manquantes."
        )

    return impacts
