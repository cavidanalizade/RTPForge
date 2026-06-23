"""Physical reel-window mechanics for RTPForge."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from rtpforge.constants import EXPECTED_REEL_COUNT, EXPECTED_ROW_COUNT
from rtpforge.exceptions import InvalidGameStateError

ReelWindow = tuple[str, str, str]
VisibleWindow = tuple[ReelWindow, ...]


def generate_reel_window(reel_strip: Sequence[str], stop_index: int) -> ReelWindow:
    """Return the visible top/middle/bottom symbols for one stopped reel.

    The documented orientation is:

    - top: ``strip[(stop - 1) mod reel_length]``
    - middle: ``strip[stop]``
    - bottom: ``strip[(stop + 1) mod reel_length]``
    """
    _validate_reel_strip(reel_strip)
    _validate_stop_index(reel_strip, stop_index)

    reel_length = len(reel_strip)
    return (
        reel_strip[(stop_index - 1) % reel_length],
        reel_strip[stop_index],
        reel_strip[(stop_index + 1) % reel_length],
    )


def generate_visible_window(
    reel_strips: Sequence[Sequence[str]], stop_indexes: Sequence[int]
) -> VisibleWindow:
    """Generate a full 5x3 visible window from explicit reel stop indexes."""
    if len(reel_strips) != EXPECTED_REEL_COUNT:
        raise InvalidGameStateError(
            f"expected {EXPECTED_REEL_COUNT} reel strips, got {len(reel_strips)}"
        )
    if len(stop_indexes) != EXPECTED_REEL_COUNT:
        raise InvalidGameStateError(
            f"expected {EXPECTED_REEL_COUNT} stop indexes, got {len(stop_indexes)}"
        )

    return tuple(
        generate_reel_window(reel_strip, stop_index)
        for reel_strip, stop_index in zip(reel_strips, stop_indexes, strict=True)
    )


def generate_random_stop_indexes(
    reel_strips: Sequence[Sequence[str]], rng: np.random.Generator
) -> tuple[int, ...]:
    """Generate one uniformly selected stop index for each physical reel strip."""
    if len(reel_strips) != EXPECTED_REEL_COUNT:
        raise InvalidGameStateError(
            f"expected {EXPECTED_REEL_COUNT} reel strips, got {len(reel_strips)}"
        )

    stop_indexes: list[int] = []
    for reel_strip in reel_strips:
        _validate_reel_strip(reel_strip)
        stop_indexes.append(int(rng.integers(0, len(reel_strip))))
    return tuple(stop_indexes)


def validate_visible_window(visible_window: Sequence[Sequence[str]]) -> VisibleWindow:
    """Validate and normalize a visible window into reel-major 5x3 orientation."""
    if len(visible_window) != EXPECTED_REEL_COUNT:
        raise InvalidGameStateError(
            f"visible window must contain {EXPECTED_REEL_COUNT} reels, "
            f"got {len(visible_window)}"
        )

    normalized: list[ReelWindow] = []
    for reel_index, reel_window in enumerate(visible_window):
        if len(reel_window) != EXPECTED_ROW_COUNT:
            raise InvalidGameStateError(
                f"visible window reel {reel_index} must contain "
                f"{EXPECTED_ROW_COUNT} rows, got {len(reel_window)}"
            )
        normalized.append((reel_window[0], reel_window[1], reel_window[2]))
    return tuple(normalized)


def _validate_reel_strip(reel_strip: Sequence[str]) -> None:
    """Validate that a physical reel strip can produce visible windows."""
    if not reel_strip:
        raise InvalidGameStateError("reel strip must not be empty")


def _validate_stop_index(reel_strip: Sequence[str], stop_index: int) -> None:
    """Validate that a stop index points to a physical reel position."""
    if not isinstance(stop_index, int):
        raise InvalidGameStateError("stop index must be an integer")
    if stop_index < 0 or stop_index >= len(reel_strip):
        raise InvalidGameStateError(
            f"stop index {stop_index} is outside valid range 0..{len(reel_strip) - 1}"
        )
