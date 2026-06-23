"""Tests for shared line, wild, and scatter payout evaluation."""

from __future__ import annotations

import pytest

from rtpforge.models import GameConfig
from rtpforge.payout_evaluator import (
    count_scatter_symbols,
    evaluate_line_symbols,
    evaluate_scatter_payout,
    evaluate_spin_payout,
)


def test_line_payout_without_wild(micro_config: GameConfig) -> None:
    result = evaluate_line_symbols(("A", "A", "A", "K", "K"), micro_config, payline_index=0)

    assert result.winning_symbol == "A"
    assert result.match_count == 3
    assert result.payout_multiplier == pytest.approx(2.0)
    assert result.monetary_payout == pytest.approx(2.0)
    assert result.wild_substitution_used is False


def test_line_payout_with_leading_wild(micro_config: GameConfig) -> None:
    result = evaluate_line_symbols(
        ("WILD", "A", "A", "K", "K"), micro_config, payline_index=0
    )

    assert result.winning_symbol == "A"
    assert result.match_count == 3
    assert result.wild_substitution_used is True


def test_line_payout_with_wild_between_regular_symbols(micro_config: GameConfig) -> None:
    result = evaluate_line_symbols(
        ("A", "WILD", "A", "K", "K"), micro_config, payline_index=0
    )

    assert result.winning_symbol == "A"
    assert result.match_count == 3
    assert result.wild_substitution_used is True


def test_line_payout_with_multiple_leading_wilds(micro_config: GameConfig) -> None:
    result = evaluate_line_symbols(
        ("WILD", "WILD", "A", "K", "K"), micro_config, payline_index=0
    )

    assert result.winning_symbol == "A"
    assert result.match_count == 3
    assert result.wild_substitution_used is True


def test_wild_followed_by_scatter_does_not_create_line_win(micro_config: GameConfig) -> None:
    result = evaluate_line_symbols(
        ("WILD", "SCATTER", "A", "A", "A"), micro_config, payline_index=0
    )

    assert result.is_win is False
    assert result.winning_symbol is None


def test_all_wild_sequence_uses_highest_deterministic_interpretation(
    micro_config: GameConfig,
) -> None:
    result = evaluate_line_symbols(
        ("WILD", "WILD", "WILD", "WILD", "WILD"), micro_config, payline_index=0
    )

    assert result.winning_symbol == "WILD"
    assert result.match_count == 5
    assert result.payout_multiplier == pytest.approx(20.0)
    assert result.wild_substitution_used is False


def test_substituted_symbol_can_beat_wild_own_payout(
    micro_config: GameConfig,
) -> None:
    data = micro_config.model_dump(mode="json")
    data["line_paytable"]["A"]["5"] = 30
    config = GameConfig.model_validate(data)

    result = evaluate_line_symbols(
        ("WILD", "WILD", "WILD", "WILD", "WILD"), config, payline_index=0
    )

    assert result.winning_symbol == "A"
    assert result.payout_multiplier == pytest.approx(30.0)
    assert result.wild_substitution_used is True


def test_evaluator_selects_single_highest_valid_line_payout(
    micro_config: GameConfig,
) -> None:
    result = evaluate_line_symbols(
        ("WILD", "WILD", "WILD", "K", "K"), micro_config, payline_index=0
    )

    assert result.winning_symbol == "K"
    assert result.match_count == 5
    assert result.payout_multiplier == pytest.approx(6.0)
    assert result.monetary_payout == pytest.approx(6.0)


def test_non_winning_line_has_zero_payout(micro_config: GameConfig) -> None:
    result = evaluate_line_symbols(("A", "K", "A", "A", "A"), micro_config, payline_index=0)

    assert result.is_win is False
    assert result.payout_multiplier == pytest.approx(0.0)
    assert result.monetary_payout == pytest.approx(0.0)


def test_scatter_counting_and_zero_payout(micro_config: GameConfig) -> None:
    window = _window_with_scatter_count(0)

    assert count_scatter_symbols(window, micro_config) == 0
    assert evaluate_scatter_payout(window, micro_config).monetary_payout == pytest.approx(0.0)


def test_scatter_count_below_minimum_has_zero_payout(micro_config: GameConfig) -> None:
    result = evaluate_scatter_payout(_window_with_scatter_count(2), micro_config)

    assert result.scatter_count == 2
    assert result.payout_count is None
    assert result.monetary_payout == pytest.approx(0.0)


@pytest.mark.parametrize(
    ("scatter_count", "payout_count", "payout_multiplier", "monetary_payout"),
    [(3, 3, 2.0, 6.0), (4, 4, 5.0, 15.0), (5, 5, 20.0, 60.0)],
)
def test_configured_scatter_payouts(
    micro_config: GameConfig,
    scatter_count: int,
    payout_count: int,
    payout_multiplier: float,
    monetary_payout: float,
) -> None:
    result = evaluate_scatter_payout(_window_with_scatter_count(scatter_count), micro_config)

    assert result.scatter_count == scatter_count
    assert result.payout_count == payout_count
    assert result.payout_multiplier == pytest.approx(payout_multiplier)
    assert result.monetary_payout == pytest.approx(monetary_payout)


def test_scatter_count_above_largest_key_uses_largest_eligible_award(
    micro_config: GameConfig,
) -> None:
    result = evaluate_scatter_payout(_window_with_scatter_count(6), micro_config)

    assert result.scatter_count == 6
    assert result.payout_count == 5
    assert result.payout_multiplier == pytest.approx(20.0)
    assert result.monetary_payout == pytest.approx(60.0)


def test_scatter_and_line_payouts_can_coexist(micro_config: GameConfig) -> None:
    window = (
        ("SCATTER", "A", "K"),
        ("K", "A", "SCATTER"),
        ("K", "A", "SCATTER"),
        ("K", "K", "K"),
        ("K", "K", "K"),
    )

    result = evaluate_spin_payout(window, micro_config)

    assert result.line_results[1].winning_symbol == "A"
    assert result.total_line_payout == pytest.approx(2.0)
    assert result.scatter_result.scatter_count == 3
    assert result.total_scatter_payout == pytest.approx(6.0)
    assert result.total_payout == pytest.approx(8.0)
    assert result.total_payout_multiplier == pytest.approx(8.0 / 3.0)


def test_micro_config_file_is_loadable(micro_config: GameConfig) -> None:
    assert micro_config.game_id == "test_micro_slot"
    assert micro_config.active_paylines == 3
    assert micro_config.bet_per_line() == pytest.approx(1.0)


def test_payout_evaluator_uses_total_bet_override(micro_config: GameConfig) -> None:
    result = evaluate_line_symbols(
        ("A", "A", "A", "K", "K"),
        micro_config,
        payline_index=0,
        total_bet=6.0,
    )

    assert result.payout_multiplier == pytest.approx(2.0)
    assert result.monetary_payout == pytest.approx(4.0)


def _window_with_scatter_count(scatter_count: int) -> tuple[tuple[str, str, str], ...]:
    """Create a valid 5x3 window with a requested number of visible scatters."""
    symbols = ["SCATTER"] * scatter_count + ["A"] * (15 - scatter_count)
    window: list[tuple[str, str, str]] = []
    for reel_index in range(5):
        offset = reel_index * 3
        window.append((symbols[offset], symbols[offset + 1], symbols[offset + 2]))
    return tuple(window)
