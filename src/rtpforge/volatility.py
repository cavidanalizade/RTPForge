"""Project-defined volatility classification."""

from __future__ import annotations


def classify_volatility(
    payout_multiplier_standard_deviation: float,
    *,
    low_threshold: float = 3.0,
    high_threshold: float = 8.0,
) -> str:
    """Classify volatility using RTPForge project-defined thresholds.

    These labels are heuristic project categories, not universal industry
    standards.
    """
    if payout_multiplier_standard_deviation < low_threshold:
        return "Low"
    if payout_multiplier_standard_deviation < high_threshold:
        return "Medium"
    return "High"
