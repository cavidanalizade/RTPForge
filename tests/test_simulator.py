"""Tests for deterministic batched Monte Carlo simulation."""

from __future__ import annotations

from rtpforge.metrics import calculate_simulation_metrics
from rtpforge.models import GameConfig, SimulationConfig
from rtpforge.simulator import bucket_for_multiplier, run_simulation
from rtpforge.theoretical import calculate_theoretical_rtp


def test_simulation_is_reproducible_for_fixed_seed(micro_config: GameConfig) -> None:
    simulation_config = SimulationConfig(
        spin_count=10_000,
        random_seed=123,
        batch_size=1_000,
        total_bet=micro_config.default_total_bet,
    )

    first = run_simulation(micro_config, simulation_config)
    second = run_simulation(micro_config, simulation_config)

    assert first == second


def test_simulation_final_aggregates_do_not_change_with_batch_size(
    micro_config: GameConfig,
) -> None:
    first = run_simulation(
        micro_config,
        SimulationConfig(
            spin_count=10_000,
            random_seed=99,
            batch_size=1_000,
            total_bet=micro_config.default_total_bet,
        ),
    )
    second = run_simulation(
        micro_config,
        SimulationConfig(
            spin_count=10_000,
            random_seed=99,
            batch_size=20_000,
            total_bet=micro_config.default_total_bet,
        ),
    )

    assert first.total_payout == second.total_payout
    assert first.payout_multiplier_sum == second.payout_multiplier_sum
    assert first.payout_bucket_counts == second.payout_bucket_counts
    assert first.convergence == second.convergence


def test_simulation_uses_streaming_aggregates(micro_config: GameConfig) -> None:
    result = run_simulation(
        micro_config,
        SimulationConfig(
            spin_count=10_000,
            random_seed=7,
            batch_size=500,
            total_bet=micro_config.default_total_bet,
        ),
    )

    assert result.completed_spins == 10_000
    assert result.total_wager == 10_000 * float(micro_config.default_total_bet)
    assert result.winning_spins + result.zero_payout_spins == result.completed_spins
    assert sum(result.payout_bucket_counts.values()) == result.completed_spins
    assert result.convergence[-1].spins == 10_000
    assert result.cancelled is False


def test_payout_bucket_boundaries_are_non_overlapping() -> None:
    assert bucket_for_multiplier(0.0) == "0x"
    assert bucket_for_multiplier(0.5) == "0x-1x"
    assert bucket_for_multiplier(1.0) == "1x-2x"
    assert bucket_for_multiplier(2.0) == "2x-5x"
    assert bucket_for_multiplier(5.0) == "5x-10x"
    assert bucket_for_multiplier(10.0) == "10x-20x"
    assert bucket_for_multiplier(20.0) == "20x-50x"
    assert bucket_for_multiplier(50.0) == "50x-100x"
    assert bucket_for_multiplier(100.0) == "100x-500x"
    assert bucket_for_multiplier(500.0) == "500x+"


def test_simulation_rtp_converges_near_theoretical_rtp(
    classic_config: GameConfig,
) -> None:
    theoretical = calculate_theoretical_rtp(classic_config)
    simulation = run_simulation(
        classic_config,
        SimulationConfig(
            spin_count=100_000,
            random_seed=42,
            batch_size=10_000,
            total_bet=classic_config.default_total_bet,
        ),
    )
    metrics = calculate_simulation_metrics(
        simulation,
        theoretical_rtp=theoretical.theoretical_rtp,
    )

    assert abs(metrics.rtp_deviation) < 0.02
    assert metrics.confidence_interval_95.lower <= theoretical.theoretical_rtp
    assert metrics.confidence_interval_95.upper >= theoretical.theoretical_rtp
