from __future__ import annotations


def normalize_score(value: float, minimum: float = 0, maximum: float = 100) -> float:
    if maximum <= minimum:
        raise ValueError("maximum must be greater than minimum")
    clipped = min(max(value, minimum), maximum)
    return round(((clipped - minimum) / (maximum - minimum)) * 100, 1)


def _classify(score: float, bands: list[tuple[int, int, str]]) -> str:
    for lower, upper, label in bands:
        if lower <= score <= upper:
            return label
    return bands[-1][2]


def classify_risk_level(score: float) -> str:
    return _classify(
        score,
        [
            (0, 19, "faible"),
            (20, 39, "modere"),
            (40, 59, "significatif"),
            (60, 79, "eleve"),
            (80, 100, "tres eleve"),
        ],
    )


def classify_confidence_level(score: float) -> str:
    return _classify(score, [(0, 39, "faible"), (40, 69, "moyen"), (70, 100, "eleve")])

