"""Analytical expected-value and RTP calculations for RTPForge."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import product

from rtpforge.models import GameConfig
from rtpforge.payout_evaluator import evaluate_line_symbols, evaluate_scatter_payout
from rtpforge.reel_math import generate_reel_window


@dataclass(frozen=True, slots=True)
class PaylineExpectedValue:
    """Expected payout contribution for one configured payline."""

    payline_index: int
    payline_id: str
    expected_payout: float
    rtp_contribution: float


@dataclass(frozen=True, slots=True)
class ScatterExpectedValue:
    """Expected scatter payout from exact reel-level count distributions."""

    expected_payout: float
    rtp_contribution: float
    count_distribution: dict[int, float]


@dataclass(frozen=True, slots=True)
class TheoreticalAnalysisResult:
    """Analytical theoretical RTP summary."""

    total_bet: float
    expected_payout: float
    theoretical_rtp: float
    house_edge: float
    expected_line_payout: float
    expected_scatter_payout: float
    line_rtp_contribution: float
    scatter_rtp_contribution: float
    payline_results: tuple[PaylineExpectedValue, ...]
    scatter_result: ScatterExpectedValue


def calculate_theoretical_rtp(
    config: GameConfig,
    *,
    total_bet: float | None = None,
) -> TheoreticalAnalysisResult:
    """Calculate analytical expected payout and RTP for a configuration."""
    resolved_total_bet = float(config.default_total_bet if total_bet is None else total_bet)
    if resolved_total_bet <= 0:
        raise ValueError("total bet must be positive")

    payline_results = tuple(
        calculate_payline_expected_value(
            config,
            payline_index=payline_index,
            total_bet=resolved_total_bet,
        )
        for payline_index in range(len(config.paylines))
    )
    scatter_result = calculate_scatter_expected_value(config, total_bet=resolved_total_bet)
    expected_line_payout = sum(result.expected_payout for result in payline_results)
    expected_scatter_payout = scatter_result.expected_payout
    expected_payout = expected_line_payout + expected_scatter_payout
    theoretical_rtp = expected_payout / resolved_total_bet

    return TheoreticalAnalysisResult(
        total_bet=resolved_total_bet,
        expected_payout=expected_payout,
        theoretical_rtp=theoretical_rtp,
        house_edge=1.0 - theoretical_rtp,
        expected_line_payout=expected_line_payout,
        expected_scatter_payout=expected_scatter_payout,
        line_rtp_contribution=expected_line_payout / resolved_total_bet,
        scatter_rtp_contribution=expected_scatter_payout / resolved_total_bet,
        payline_results=payline_results,
        scatter_result=scatter_result,
    )


def calculate_payline_expected_value(
    config: GameConfig,
    *,
    payline_index: int,
    total_bet: float | None = None,
) -> PaylineExpectedValue:
    """Calculate exact expected payout for one payline by symbol enumeration."""
    resolved_total_bet = float(config.default_total_bet if total_bet is None else total_bet)
    payline = config.paylines[payline_index]
    reel_distributions = tuple(symbol_distribution_for_reel(strip) for strip in config.reel_strips)
    expected_payout = 0.0

    for outcome in product(*reel_distributions):
        symbols = tuple(symbol for symbol, _probability in outcome)
        probability = 1.0
        for _symbol, symbol_probability in outcome:
            probability *= symbol_probability

        line_result = evaluate_line_symbols(
            symbols,
            config,
            payline_index=payline_index,
            total_bet=resolved_total_bet,
        )
        expected_payout += probability * line_result.monetary_payout

    return PaylineExpectedValue(
        payline_index=payline_index,
        payline_id=payline.id,
        expected_payout=expected_payout,
        rtp_contribution=expected_payout / resolved_total_bet,
    )


def symbol_distribution_for_reel(reel_strip: tuple[str, ...]) -> tuple[tuple[str, float], ...]:
    """Return physical-strip symbol probabilities for a reel."""
    counts = Counter(reel_strip)
    reel_length = len(reel_strip)
    return tuple(
        (symbol_id, count / reel_length)
        for symbol_id, count in sorted(counts.items(), key=lambda item: item[0])
    )


def calculate_scatter_expected_value(
    config: GameConfig,
    *,
    total_bet: float | None = None,
) -> ScatterExpectedValue:
    """Calculate exact scatter EV using reel-level count distributions and DP."""
    resolved_total_bet = float(config.default_total_bet if total_bet is None else total_bet)
    count_distribution = scatter_count_distribution(config)
    expected_payout = 0.0

    for scatter_count, probability in count_distribution.items():
        window = _window_with_scatter_count(scatter_count, config)
        scatter_result = evaluate_scatter_payout(window, config, total_bet=resolved_total_bet)
        expected_payout += probability * scatter_result.monetary_payout

    return ScatterExpectedValue(
        expected_payout=expected_payout,
        rtp_contribution=expected_payout / resolved_total_bet,
        count_distribution=count_distribution,
    )


def scatter_count_distribution(config: GameConfig) -> dict[int, float]:
    """Return the exact total visible-scatter count distribution."""
    if not config.scatter.enabled or config.scatter.symbol_id is None:
        return {0: 1.0}

    combined: dict[int, float] = {0: 1.0}
    for reel_index, _reel_strip in enumerate(config.reel_strips):
        reel_distribution = scatter_count_distribution_for_reel(config, reel_index)
        next_combined: dict[int, float] = {}
        for existing_count, existing_probability in combined.items():
            for reel_count, reel_probability in reel_distribution.items():
                next_count = existing_count + reel_count
                next_combined[next_count] = (
                    next_combined.get(next_count, 0.0)
                    + existing_probability * reel_probability
                )
        combined = next_combined

    return dict(sorted(combined.items()))


def scatter_count_distribution_for_reel(config: GameConfig, reel_index: int) -> dict[int, float]:
    """Return visible scatter-count probabilities for one physical reel."""
    if not config.scatter.enabled or config.scatter.symbol_id is None:
        return {0: 1.0}

    reel_strip = config.reel_strips[reel_index]
    counts: Counter[int] = Counter()
    for stop_index in range(len(reel_strip)):
        window = generate_reel_window(reel_strip, stop_index)
        counts[sum(1 for symbol_id in window if symbol_id == config.scatter.symbol_id)] += 1

    reel_length = len(reel_strip)
    return dict(sorted((count, stops / reel_length) for count, stops in counts.items()))


def _window_with_scatter_count(
    scatter_count: int, config: GameConfig
) -> tuple[tuple[str, str, str], ...]:
    """Create a valid synthetic window containing exactly ``scatter_count`` scatters."""
    scatter_symbol = config.scatter.symbol_id or "__NO_SCATTER__"
    filler_symbol = next(symbol.id for symbol in config.symbols if symbol.id != scatter_symbol)
    symbols = [scatter_symbol] * scatter_count + [filler_symbol] * (
        config.reels * config.rows - scatter_count
    )
    window: list[tuple[str, str, str]] = []
    for reel_index in range(config.reels):
        offset = reel_index * config.rows
        window.append((symbols[offset], symbols[offset + 1], symbols[offset + 2]))
    return tuple(window)
