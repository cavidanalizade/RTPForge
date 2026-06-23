"""Tests for statistical metrics."""

from __future__ import annotations

import pytest

from rtpforge.metrics import calculate_simulation_metrics
from rtpforge.models import GameConfig, SimulationConfig
from rtpforge.simulator import run_simulation


def test_metrics_calculate_rtp_frequency_variance_and_ci(micro_config: GameConfig) -> None:
    result = run_simulation(
        micro_config,
        SimulationConfig(
            spin_count=10_000,
            random_seed=11,
            batch_size=1_000,
            total_bet=micro_config.default_total_bet,
        ),
    )

    metrics = calculate_simulation_metrics(result, theoretical_rtp=1.0)

    assert metrics.simulated_rtp == pytest.approx(result.total_payout / result.total_wager)
    assert metrics.hit_frequency == pytest.approx(result.winning_spins / result.completed_spins)
    assert metrics.zero_win_probability == pytest.approx(
        result.zero_payout_spins / result.completed_spins
    )
    assert metrics.payout_multiplier_variance >= 0
    assert metrics.standard_error >= 0
    assert metrics.confidence_interval_95.lower <= metrics.simulated_rtp
    assert metrics.confidence_interval_95.upper >= metrics.simulated_rtp
    assert metrics.rtp_deviation == pytest.approx(metrics.simulated_rtp - 1.0)
    assert metrics.volatility in {"Low", "Medium", "High"}
