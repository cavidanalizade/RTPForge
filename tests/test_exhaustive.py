"""Tests for exhaustive physical stop enumeration."""

from __future__ import annotations

import pytest

from rtpforge.exhaustive import count_stop_combinations, run_exhaustive_analysis
from rtpforge.models import GameConfig


def test_exhaustive_analysis_enumerates_all_micro_stops(micro_config: GameConfig) -> None:
    result = run_exhaustive_analysis(micro_config)

    assert count_stop_combinations(micro_config) == 4**5
    assert result.total_combinations == 4**5
    assert result.total_wager == pytest.approx(3.0 * 4**5)
    assert sum(result.payout_multiplier_distribution.values()) == result.total_combinations
    assert result.average_payout == pytest.approx(result.total_payout / result.total_combinations)
    assert result.exact_rtp == pytest.approx(result.total_payout / result.total_wager)
    assert result.hit_frequency + result.zero_win_probability == pytest.approx(1.0)
    assert result.max_payout_multiplier == pytest.approx(result.max_payout / 3.0)


def test_exhaustive_analysis_can_enforce_combination_limit(
    micro_config: GameConfig,
) -> None:
    with pytest.raises(Exception, match="limit"):
        run_exhaustive_analysis(micro_config, max_combinations=10)
