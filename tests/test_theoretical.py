"""Tests for analytical theoretical RTP calculations."""

from __future__ import annotations

import pytest

from rtpforge.exhaustive import run_exhaustive_analysis
from rtpforge.models import GameConfig
from rtpforge.theoretical import (
    calculate_theoretical_rtp,
    scatter_count_distribution,
    scatter_count_distribution_for_reel,
    symbol_distribution_for_reel,
)


def test_symbol_distribution_uses_physical_reel_frequencies(
    micro_config: GameConfig,
) -> None:
    distribution = dict(symbol_distribution_for_reel(micro_config.reel_strips[0]))

    assert distribution == {
        "A": pytest.approx(0.25),
        "K": pytest.approx(0.25),
        "SCATTER": pytest.approx(0.25),
        "WILD": pytest.approx(0.25),
    }


def test_scatter_distribution_handles_within_reel_dependencies(
    micro_config: GameConfig,
) -> None:
    first_reel_distribution = scatter_count_distribution_for_reel(micro_config, 0)
    total_distribution = scatter_count_distribution(micro_config)

    assert first_reel_distribution == {0: pytest.approx(0.25), 1: pytest.approx(0.75)}
    assert sum(total_distribution.values()) == pytest.approx(1.0)
    assert set(total_distribution) == {0, 1, 2, 3, 4, 5}


def test_analytical_theoretical_rtp_matches_exhaustive_micro_config(
    micro_config: GameConfig,
) -> None:
    theoretical = calculate_theoretical_rtp(micro_config)
    exhaustive = run_exhaustive_analysis(micro_config)

    assert theoretical.expected_payout == pytest.approx(exhaustive.average_payout)
    assert theoretical.theoretical_rtp == pytest.approx(exhaustive.exact_rtp)
    assert theoretical.line_rtp_contribution + theoretical.scatter_rtp_contribution == (
        pytest.approx(theoretical.theoretical_rtp)
    )
    assert len(theoretical.payline_results) == micro_config.active_paylines
