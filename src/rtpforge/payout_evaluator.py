"""Shared payout evaluation for lines and visible scatter symbols."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from rtpforge.exceptions import InvalidGameStateError
from rtpforge.models import GameConfig
from rtpforge.reel_math import validate_visible_window
from rtpforge.slot_engine import extract_payline_symbols


@dataclass(frozen=True, slots=True)
class LinePayoutResult:
    """Result of evaluating one configured payline."""

    payline_index: int
    evaluated_symbols: tuple[str, ...]
    winning_symbol: str | None
    match_count: int
    payout_multiplier: float
    monetary_payout: float
    wild_substitution_used: bool

    @property
    def is_win(self) -> bool:
        """Return whether this line pays a positive amount."""
        return self.monetary_payout > 0


@dataclass(frozen=True, slots=True)
class ScatterPayoutResult:
    """Result of evaluating scatter symbols visible anywhere in the window."""

    scatter_symbol: str | None
    scatter_count: int
    payout_count: int | None
    payout_multiplier: float
    monetary_payout: float

    @property
    def is_win(self) -> bool:
        """Return whether the visible scatter count pays a positive amount."""
        return self.monetary_payout > 0


@dataclass(frozen=True, slots=True)
class SpinPayoutResult:
    """Combined line and scatter payout result for one visible spin window."""

    line_results: tuple[LinePayoutResult, ...]
    scatter_result: ScatterPayoutResult
    total_bet: float
    bet_per_line: float
    total_line_payout: float
    total_scatter_payout: float
    total_payout: float
    total_payout_multiplier: float

    @property
    def is_win(self) -> bool:
        """Return whether the spin has any positive payout."""
        return self.total_payout > 0


def evaluate_line_symbols(
    symbols: Sequence[str],
    config: GameConfig,
    *,
    payline_index: int,
    total_bet: float | None = None,
) -> LinePayoutResult:
    """Evaluate one left-to-right line sequence with shared payout rules.

    The evaluator chooses exactly one interpretation: the highest positive
    payout available from the configured line paytable.
    """
    evaluated_symbols = tuple(symbols)
    if len(evaluated_symbols) != config.reels:
        raise InvalidGameStateError(
            f"line evaluation requires {config.reels} symbols, got {len(evaluated_symbols)}"
        )

    bet_per_line = config.bet_per_line(total_bet)
    symbols_by_id = {symbol.id: symbol for symbol in config.symbols}
    best_result: LinePayoutResult | None = None

    for candidate_symbol in _candidate_line_symbols(config):
        if symbols_by_id[candidate_symbol].is_scatter:
            continue

        match_count, wild_substitution_used = _count_left_to_right_matches(
            evaluated_symbols, candidate_symbol, config
        )
        if match_count < config.minimum_line_match:
            continue

        payout_multiplier = float(config.line_paytable[candidate_symbol].get(match_count, 0.0))
        if payout_multiplier <= 0:
            continue

        result = LinePayoutResult(
            payline_index=payline_index,
            evaluated_symbols=evaluated_symbols,
            winning_symbol=candidate_symbol,
            match_count=match_count,
            payout_multiplier=payout_multiplier,
            monetary_payout=payout_multiplier * bet_per_line,
            wild_substitution_used=wild_substitution_used,
        )
        if best_result is None or result.monetary_payout > best_result.monetary_payout:
            best_result = result

    if best_result is not None:
        return best_result

    return LinePayoutResult(
        payline_index=payline_index,
        evaluated_symbols=evaluated_symbols,
        winning_symbol=None,
        match_count=0,
        payout_multiplier=0.0,
        monetary_payout=0.0,
        wild_substitution_used=False,
    )


def count_scatter_symbols(visible_window: Sequence[Sequence[str]], config: GameConfig) -> int:
    """Count configured scatter symbols anywhere in a 5x3 visible window."""
    if not config.scatter.enabled or config.scatter.symbol_id is None:
        return 0

    normalized_window = validate_visible_window(visible_window)
    return sum(
        1
        for reel_window in normalized_window
        for symbol_id in reel_window
        if symbol_id == config.scatter.symbol_id
    )


def evaluate_scatter_payout(
    visible_window: Sequence[Sequence[str]],
    config: GameConfig,
    *,
    total_bet: float | None = None,
) -> ScatterPayoutResult:
    """Evaluate configured scatter payout for one visible window.

    If the scatter count is greater than the largest configured paytable key,
    the largest eligible configured key is used. For example, six visible
    scatters with a ``3/4/5`` paytable are paid as the five-scatter award.
    """
    total_wager = _resolve_total_bet(config, total_bet)
    scatter_count = count_scatter_symbols(visible_window, config)

    if not config.scatter.enabled or config.scatter.symbol_id is None:
        return ScatterPayoutResult(None, scatter_count, None, 0.0, 0.0)

    payout_count = _largest_eligible_scatter_count(scatter_count, config)
    if payout_count is None:
        return ScatterPayoutResult(config.scatter.symbol_id, scatter_count, None, 0.0, 0.0)

    payout_multiplier = float(config.scatter_paytable[payout_count])
    payout_basis = _scatter_payout_basis(config, total_wager)
    return ScatterPayoutResult(
        scatter_symbol=config.scatter.symbol_id,
        scatter_count=scatter_count,
        payout_count=payout_count,
        payout_multiplier=payout_multiplier,
        monetary_payout=payout_multiplier * payout_basis,
    )


def evaluate_spin_payout(
    visible_window: Sequence[Sequence[str]],
    config: GameConfig,
    *,
    total_bet: float | None = None,
) -> SpinPayoutResult:
    """Evaluate all configured paylines plus scatter payout for one spin."""
    total_wager = _resolve_total_bet(config, total_bet)
    normalized_window = validate_visible_window(visible_window)
    line_results = tuple(
        evaluate_line_symbols(
            extract_payline_symbols(normalized_window, payline),
            config,
            payline_index=payline_index,
            total_bet=total_wager,
        )
        for payline_index, payline in enumerate(config.paylines)
    )
    scatter_result = evaluate_scatter_payout(
        normalized_window,
        config,
        total_bet=total_wager,
    )
    total_line_payout = sum(result.monetary_payout for result in line_results)
    total_scatter_payout = scatter_result.monetary_payout
    total_payout = total_line_payout + total_scatter_payout

    return SpinPayoutResult(
        line_results=line_results,
        scatter_result=scatter_result,
        total_bet=total_wager,
        bet_per_line=config.bet_per_line(total_wager),
        total_line_payout=total_line_payout,
        total_scatter_payout=total_scatter_payout,
        total_payout=total_payout,
        total_payout_multiplier=total_payout / total_wager,
    )


def _candidate_line_symbols(config: GameConfig) -> tuple[str, ...]:
    """Return configured line-paytable symbols in deterministic order."""
    return tuple(config.line_paytable)


def _count_left_to_right_matches(
    symbols: tuple[str, ...], candidate_symbol: str, config: GameConfig
) -> tuple[int, bool]:
    """Count consecutive left-to-right matches for one candidate symbol."""
    match_count = 0
    wild_substitution_used = False

    for actual_symbol in symbols:
        if actual_symbol == candidate_symbol:
            match_count += 1
            continue
        if _wild_substitutes_for(actual_symbol, candidate_symbol, config):
            match_count += 1
            wild_substitution_used = True
            continue
        break

    return match_count, wild_substitution_used


def _wild_substitutes_for(actual_symbol: str, candidate_symbol: str, config: GameConfig) -> bool:
    """Return whether an actual wild can represent a candidate symbol."""
    return (
        config.wild.enabled
        and config.wild.symbol_id is not None
        and actual_symbol == config.wild.symbol_id
        and candidate_symbol in config.wild.substitutes_for
    )


def _largest_eligible_scatter_count(scatter_count: int, config: GameConfig) -> int | None:
    """Return the largest configured scatter count not exceeding the visible count."""
    eligible_counts = [count for count in config.scatter_paytable if count <= scatter_count]
    if not eligible_counts:
        return None
    return max(eligible_counts)


def _scatter_payout_basis(config: GameConfig, total_bet: float) -> float:
    """Return the monetary basis for scatter multipliers."""
    if config.scatter.payout_basis == "total_bet":
        return total_bet
    return config.bet_per_line(total_bet)


def _resolve_total_bet(config: GameConfig, total_bet: float | None) -> float:
    """Resolve and validate the total bet for payout calculations."""
    resolved_total_bet = float(config.default_total_bet if total_bet is None else total_bet)
    if resolved_total_bet <= 0:
        raise InvalidGameStateError("total bet must be positive")
    return resolved_total_bet
