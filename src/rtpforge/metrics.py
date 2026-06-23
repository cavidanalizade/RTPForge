"""Simulation and RTP metrics."""

from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

from rtpforge.simulator import SimulationResult
from rtpforge.volatility import classify_volatility


@dataclass(frozen=True, slots=True)
class ConfidenceInterval:
    """Approximate confidence interval for RTP."""

    confidence_level: float
    lower: float
    upper: float
    methodology: str


@dataclass(frozen=True, slots=True)
class SimulationMetrics:
    """Derived statistical metrics for one simulation result."""

    simulated_rtp: float
    house_edge: float
    hit_frequency: float
    zero_win_probability: float
    average_payout_per_spin: float
    average_payout_per_winning_spin: float
    maximum_win_multiplier: float
    payout_multiplier_variance: float
    payout_multiplier_standard_deviation: float
    standard_error: float
    confidence_interval_95: ConfidenceInterval
    rtp_deviation: float | None
    volatility: str


def calculate_simulation_metrics(
    result: SimulationResult,
    *,
    theoretical_rtp: float | None = None,
) -> SimulationMetrics:
    """Calculate RTP, variance, confidence interval, and volatility metrics."""
    if result.completed_spins <= 0:
        raise ValueError("simulation result must contain at least one completed spin")

    simulated_rtp = result.total_payout / result.total_wager
    mean_multiplier = result.payout_multiplier_sum / result.completed_spins
    variance = _sample_variance(
        result.payout_multiplier_sum,
        result.payout_multiplier_sum_squares,
        result.completed_spins,
    )
    standard_deviation = sqrt(variance)
    standard_error = standard_deviation / sqrt(result.completed_spins)
    margin = 1.96 * standard_error
    winning_spins = result.winning_spins

    return SimulationMetrics(
        simulated_rtp=simulated_rtp,
        house_edge=1.0 - simulated_rtp,
        hit_frequency=winning_spins / result.completed_spins,
        zero_win_probability=result.zero_payout_spins / result.completed_spins,
        average_payout_per_spin=result.total_payout / result.completed_spins,
        average_payout_per_winning_spin=(
            result.total_payout / winning_spins if winning_spins > 0 else 0.0
        ),
        maximum_win_multiplier=result.max_payout_multiplier,
        payout_multiplier_variance=variance,
        payout_multiplier_standard_deviation=standard_deviation,
        standard_error=standard_error,
        confidence_interval_95=ConfidenceInterval(
            confidence_level=0.95,
            lower=mean_multiplier - margin,
            upper=mean_multiplier + margin,
            methodology="Approximate normal interval on payout multiplier mean",
        ),
        rtp_deviation=(
            simulated_rtp - theoretical_rtp if theoretical_rtp is not None else None
        ),
        volatility=classify_volatility(standard_deviation),
    )


def _sample_variance(total: float, total_squares: float, count: int) -> float:
    """Return sample variance using denominator n - 1."""
    if count < 2:
        return 0.0
    mean = total / count
    numerator = total_squares - count * mean**2
    return max(0.0, numerator / (count - 1))
