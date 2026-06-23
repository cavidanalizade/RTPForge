"""Batched Monte Carlo simulation for RTPForge."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from rtpforge.models import GameConfig, SimulationConfig
from rtpforge.payout_evaluator import evaluate_spin_payout
from rtpforge.slot_engine import generate_spin

PAYOUT_BUCKET_LABELS = (
    "0x",
    "0x-1x",
    "1x-2x",
    "2x-5x",
    "5x-10x",
    "10x-20x",
    "20x-50x",
    "50x-100x",
    "100x-500x",
    "500x+",
)


@dataclass(frozen=True, slots=True)
class SimulationProgress:
    """Progress callback payload for long-running simulations."""

    completed_spins: int
    requested_spins: int
    current_rtp: float


@dataclass(frozen=True, slots=True)
class ConvergencePoint:
    """RTP value observed at a fixed simulation checkpoint."""

    spins: int
    rtp: float


@dataclass(frozen=True, slots=True)
class SimulationResult:
    """Streaming aggregate result from a Monte Carlo run."""

    requested_spins: int
    completed_spins: int
    random_seed: int
    batch_size: int
    total_bet: float
    total_wager: float
    total_payout: float
    payout_multiplier_sum: float
    payout_multiplier_sum_squares: float
    winning_spins: int
    zero_payout_spins: int
    max_payout: float
    max_payout_multiplier: float
    payout_bucket_counts: dict[str, int]
    convergence: tuple[ConvergencePoint, ...]
    cancelled: bool


def run_simulation(
    config: GameConfig,
    simulation_config: SimulationConfig,
    *,
    progress_callback: Callable[[SimulationProgress], bool | None] | None = None,
) -> SimulationResult:
    """Run a deterministic batched Monte Carlo simulation."""
    rng = np.random.default_rng(simulation_config.random_seed)
    total_bet = float(simulation_config.total_bet)
    payout_bucket_counts = {label: 0 for label in PAYOUT_BUCKET_LABELS}
    checkpoint_targets = _checkpoint_targets(simulation_config.spin_count)
    convergence: list[ConvergencePoint] = []

    completed_spins = 0
    total_payout = 0.0
    payout_multiplier_sum = 0.0
    payout_multiplier_sum_squares = 0.0
    winning_spins = 0
    max_payout = 0.0
    cancelled = False

    for batch_start in range(0, simulation_config.spin_count, simulation_config.batch_size):
        batch_end = min(
            batch_start + simulation_config.batch_size,
            simulation_config.spin_count,
        )
        for _spin_index in range(batch_start, batch_end):
            spin = generate_spin(config, rng)
            payout = evaluate_spin_payout(spin.visible_window, config, total_bet=total_bet)
            completed_spins += 1

            total_payout += payout.total_payout
            payout_multiplier_sum += payout.total_payout_multiplier
            payout_multiplier_sum_squares += payout.total_payout_multiplier**2
            if payout.total_payout > 0:
                winning_spins += 1
            max_payout = max(max_payout, payout.total_payout)
            payout_bucket_counts[bucket_for_multiplier(payout.total_payout_multiplier)] += 1

            while checkpoint_targets and completed_spins >= checkpoint_targets[0]:
                current_rtp = total_payout / (completed_spins * total_bet)
                convergence.append(
                    ConvergencePoint(spins=checkpoint_targets.pop(0), rtp=current_rtp)
                )
                if progress_callback is not None:
                    should_continue = progress_callback(
                        SimulationProgress(
                            completed_spins=completed_spins,
                            requested_spins=simulation_config.spin_count,
                            current_rtp=current_rtp,
                        )
                    )
                    if should_continue is False:
                        cancelled = True
                        break
            if cancelled:
                break
        if cancelled:
            break

    total_wager = completed_spins * total_bet
    zero_payout_spins = completed_spins - winning_spins
    return SimulationResult(
        requested_spins=simulation_config.spin_count,
        completed_spins=completed_spins,
        random_seed=simulation_config.random_seed,
        batch_size=simulation_config.batch_size,
        total_bet=total_bet,
        total_wager=total_wager,
        total_payout=total_payout,
        payout_multiplier_sum=payout_multiplier_sum,
        payout_multiplier_sum_squares=payout_multiplier_sum_squares,
        winning_spins=winning_spins,
        zero_payout_spins=zero_payout_spins,
        max_payout=max_payout,
        max_payout_multiplier=max_payout / total_bet if total_bet > 0 else 0.0,
        payout_bucket_counts=payout_bucket_counts,
        convergence=tuple(convergence),
        cancelled=cancelled,
    )


def bucket_for_multiplier(multiplier: float) -> str:
    """Return a non-overlapping payout bucket label for a payout multiplier."""
    if multiplier == 0:
        return "0x"
    if multiplier < 1:
        return "0x-1x"
    if multiplier < 2:
        return "1x-2x"
    if multiplier < 5:
        return "2x-5x"
    if multiplier < 10:
        return "5x-10x"
    if multiplier < 20:
        return "10x-20x"
    if multiplier < 50:
        return "20x-50x"
    if multiplier < 100:
        return "50x-100x"
    if multiplier < 500:
        return "100x-500x"
    return "500x+"


def _checkpoint_targets(spin_count: int, checkpoint_count: int = 10) -> list[int]:
    """Return fixed checkpoint targets independent of batch size."""
    return sorted(
        {
            max(1, min(spin_count, round(spin_count * fraction / checkpoint_count)))
            for fraction in range(1, checkpoint_count + 1)
        }
    )
