"""Slot-engine helpers for deterministic spins and payline extraction."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from rtpforge.constants import EXPECTED_REEL_COUNT, EXPECTED_ROW_COUNT
from rtpforge.exceptions import InvalidGameStateError
from rtpforge.models import GameConfig, Payline
from rtpforge.reel_math import (
    VisibleWindow,
    generate_random_stop_indexes,
    generate_visible_window,
    validate_visible_window,
)


@dataclass(frozen=True, slots=True)
class SpinResult:
    """A deterministic spin outcome represented by stops and visible symbols."""

    stop_indexes: tuple[int, ...]
    visible_window: VisibleWindow


def spin_from_stops(config: GameConfig, stop_indexes: Sequence[int]) -> SpinResult:
    """Build a spin result from explicit stop indexes."""
    visible_window = generate_visible_window(config.reel_strips, stop_indexes)
    return SpinResult(stop_indexes=tuple(stop_indexes), visible_window=visible_window)


def generate_spin(config: GameConfig, rng: np.random.Generator) -> SpinResult:
    """Generate one random spin using the supplied NumPy random generator."""
    stop_indexes = generate_random_stop_indexes(config.reel_strips, rng)
    return spin_from_stops(config, stop_indexes)


def extract_payline_symbols(
    visible_window: Sequence[Sequence[str]], payline: Payline | Sequence[int]
) -> tuple[str, ...]:
    """Extract symbols from a reel-major 5x3 window using a payline definition."""
    normalized_window = validate_visible_window(visible_window)
    payline_rows = payline.rows if isinstance(payline, Payline) else tuple(payline)

    if len(payline_rows) != EXPECTED_REEL_COUNT:
        raise InvalidGameStateError(
            f"payline must contain {EXPECTED_REEL_COUNT} row indexes, "
            f"got {len(payline_rows)}"
        )

    symbols: list[str] = []
    for reel_index, row_index in enumerate(payline_rows):
        if not isinstance(row_index, int):
            raise InvalidGameStateError("payline row indexes must be integers")
        if row_index < 0 or row_index >= EXPECTED_ROW_COUNT:
            raise InvalidGameStateError(
                f"payline row index {row_index} at reel {reel_index} is outside "
                f"valid range 0..{EXPECTED_ROW_COUNT - 1}"
            )
        symbols.append(normalized_window[reel_index][row_index])
    return tuple(symbols)


def extract_all_payline_symbols(
    config: GameConfig, visible_window: Sequence[Sequence[str]]
) -> tuple[tuple[str, ...], ...]:
    """Extract every configured payline from a visible window."""
    return tuple(extract_payline_symbols(visible_window, payline) for payline in config.paylines)
