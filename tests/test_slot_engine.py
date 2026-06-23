"""Tests for deterministic spin generation and payline extraction."""

from __future__ import annotations

from typing import Any

import numpy as np
import pytest

from rtpforge.exceptions import InvalidGameStateError
from rtpforge.models import GameConfig
from rtpforge.slot_engine import extract_payline_symbols, generate_spin, spin_from_stops

WINDOW = (
    ("A0", "A1", "A2"),
    ("B0", "B1", "B2"),
    ("C0", "C1", "C2"),
    ("D0", "D1", "D2"),
    ("E0", "E1", "E2"),
)


def test_extracts_straight_top_middle_and_bottom_lines() -> None:
    assert extract_payline_symbols(WINDOW, [0, 0, 0, 0, 0]) == (
        "A0",
        "B0",
        "C0",
        "D0",
        "E0",
    )
    assert extract_payline_symbols(WINDOW, [1, 1, 1, 1, 1]) == (
        "A1",
        "B1",
        "C1",
        "D1",
        "E1",
    )
    assert extract_payline_symbols(WINDOW, [2, 2, 2, 2, 2]) == (
        "A2",
        "B2",
        "C2",
        "D2",
        "E2",
    )


def test_extracts_v_shaped_and_inverted_v_shaped_lines() -> None:
    assert extract_payline_symbols(WINDOW, [0, 1, 2, 1, 0]) == (
        "A0",
        "B1",
        "C2",
        "D1",
        "E0",
    )
    assert extract_payline_symbols(WINDOW, [2, 1, 0, 1, 2]) == (
        "A2",
        "B1",
        "C0",
        "D1",
        "E2",
    )


def test_payline_extraction_rejects_invalid_row_index() -> None:
    with pytest.raises(InvalidGameStateError, match="outside valid range"):
        extract_payline_symbols(WINDOW, [0, 1, 3, 1, 0])


def test_payline_extraction_rejects_incorrect_length() -> None:
    with pytest.raises(InvalidGameStateError, match="must contain 5 row indexes"):
        extract_payline_symbols(WINDOW, [0, 1, 2, 1])


def test_spin_from_stops_uses_configured_reel_strips(micro_config: GameConfig) -> None:
    spin = spin_from_stops(micro_config, [0, 1, 2, 3, 0])

    assert spin.stop_indexes == (0, 1, 2, 3, 0)
    assert spin.visible_window == (
        ("SCATTER", "A", "K"),
        ("A", "A", "K"),
        ("K", "WILD", "SCATTER"),
        ("K", "SCATTER", "A"),
        ("SCATTER", "A", "WILD"),
    )


def test_random_spin_generation_is_seed_reproducible(valid_config_data: dict[str, Any]) -> None:
    config = GameConfig.model_validate(valid_config_data)
    first_rng = np.random.default_rng(2026)
    second_rng = np.random.default_rng(2026)

    assert generate_spin(config, first_rng) == generate_spin(config, second_rng)
