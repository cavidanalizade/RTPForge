"""Exhaustive reel-stop enumeration for small RTPForge configurations."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import product

from rtpforge.exceptions import MathematicalValidationError
from rtpforge.models import GameConfig
from rtpforge.payout_evaluator import evaluate_spin_payout
from rtpforge.slot_engine import spin_from_stops


@dataclass(frozen=True, slots=True)
class ExhaustiveAnalysisResult:
    """Exact outcome summary from enumerating every physical stop combination."""

    total_combinations: int
    total_wager: float
    total_payout: float
    average_payout: float
    exact_rtp: float
    house_edge: float
    hit_frequency: float
    zero_win_probability: float
    max_payout: float
    max_payout_multiplier: float
    payout_multiplier_distribution: dict[float, int]


def count_stop_combinations(config: GameConfig) -> int:
    """Return the number of physical reel-stop combinations."""
    total = 1
    for reel_strip in config.reel_strips:
        total *= len(reel_strip)
    return total


def enumerate_stop_indexes(config: GameConfig) -> tuple[range, ...]:
    """Return the stop-index ranges for each configured reel."""
    return tuple(range(len(reel_strip)) for reel_strip in config.reel_strips)


def run_exhaustive_analysis(
    config: GameConfig,
    *,
    total_bet: float | None = None,
    max_combinations: int = 1_000_000,
) -> ExhaustiveAnalysisResult:
    """Enumerate every stop combination and calculate exact aggregate metrics."""
    resolved_total_bet = float(config.default_total_bet if total_bet is None else total_bet)
    if resolved_total_bet <= 0:
        raise MathematicalValidationError("total bet must be positive")

    total_combinations = count_stop_combinations(config)
    if total_combinations > max_combinations:
        raise MathematicalValidationError(
            f"exhaustive analysis would require {total_combinations} combinations; "
            f"limit is {max_combinations}"
        )

    total_payout = 0.0
    winning_spins = 0
    max_payout = 0.0
    distribution: Counter[float] = Counter()

    for stop_indexes in product(*enumerate_stop_indexes(config)):
        spin = spin_from_stops(config, stop_indexes)
        payout = evaluate_spin_payout(spin.visible_window, config, total_bet=resolved_total_bet)
        total_payout += payout.total_payout
        if payout.total_payout > 0:
            winning_spins += 1
        max_payout = max(max_payout, payout.total_payout)
        distribution[round(payout.total_payout_multiplier, 12)] += 1

    total_wager = resolved_total_bet * total_combinations
    average_payout = total_payout / total_combinations
    exact_rtp = total_payout / total_wager
    hit_frequency = winning_spins / total_combinations

    return ExhaustiveAnalysisResult(
        total_combinations=total_combinations,
        total_wager=total_wager,
        total_payout=total_payout,
        average_payout=average_payout,
        exact_rtp=exact_rtp,
        house_edge=1.0 - exact_rtp,
        hit_frequency=hit_frequency,
        zero_win_probability=1.0 - hit_frequency,
        max_payout=max_payout,
        max_payout_multiplier=max_payout / resolved_total_bet,
        payout_multiplier_distribution=dict(sorted(distribution.items())),
    )
