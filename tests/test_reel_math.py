"""Tests for physical reel-window mechanics."""

from __future__ import annotations

import numpy as np
import pytest

from rtpforge.exceptions import InvalidGameStateError
from rtpforge.reel_math import (
    generate_random_stop_indexes,
    generate_reel_window,
    generate_visible_window,
)


def test_generate_reel_window_for_normal_stop() -> None:
    assert generate_reel_window(["A", "K", "Q", "J"], 2) == ("K", "Q", "J")


def test_generate_reel_window_wraps_at_stop_zero() -> None:
    assert generate_reel_window(["A", "K", "Q", "J"], 0) == ("J", "A", "K")


def test_generate_reel_window_wraps_at_last_stop() -> None:
    assert generate_reel_window(["A", "K", "Q", "J"], 3) == ("Q", "J", "A")


def test_generate_visible_window_supports_different_reel_lengths() -> None:
    reel_strips = [
        ["A0", "A1", "A2", "A3"],
        ["B0", "B1", "B2", "B3", "B4"],
        ["C0", "C1", "C2"],
        ["D0", "D1", "D2", "D3", "D4", "D5"],
        ["E0", "E1", "E2", "E3"],
    ]

    visible_window = generate_visible_window(reel_strips, [0, 1, 2, 5, 3])

    assert visible_window == (
        ("A3", "A0", "A1"),
        ("B0", "B1", "B2"),
        ("C1", "C2", "C0"),
        ("D4", "D5", "D0"),
        ("E2", "E3", "E0"),
    )


def test_generate_reel_window_rejects_invalid_stop_indexes() -> None:
    with pytest.raises(InvalidGameStateError, match="outside valid range"):
        generate_reel_window(["A", "K"], -1)

    with pytest.raises(InvalidGameStateError, match="outside valid range"):
        generate_reel_window(["A", "K"], 2)


def test_generate_random_stop_indexes_are_seed_reproducible() -> None:
    reel_strips = [
        ["A", "K", "Q"],
        ["A", "K", "Q", "J"],
        ["A", "K"],
        ["A", "K", "Q", "J", "T"],
        ["A", "K", "Q"],
    ]
    first_rng = np.random.default_rng(12345)
    second_rng = np.random.default_rng(12345)

    assert generate_random_stop_indexes(reel_strips, first_rng) == generate_random_stop_indexes(
        reel_strips, second_rng
    )


def test_visible_window_requires_five_reels_and_five_stops() -> None:
    with pytest.raises(InvalidGameStateError, match="expected 5 reel strips"):
        generate_visible_window([["A"], ["A"], ["A"], ["A"]], [0, 0, 0, 0])

    with pytest.raises(InvalidGameStateError, match="expected 5 stop indexes"):
        generate_visible_window([["A"], ["A"], ["A"], ["A"], ["A"]], [0, 0, 0, 0])
