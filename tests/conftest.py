"""Shared pytest fixtures for RTPForge tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from rtpforge.config_loader import load_game_config
from rtpforge.models import GameConfig


@pytest.fixture
def valid_config_data() -> dict[str, Any]:
    """Return a minimal valid 5x3 configuration for configuration-layer tests."""
    return {
        "game_id": "test_config",
        "name": "Configuration Test Slot",
        "version": "0.1.0",
        "rows": 3,
        "reels": 5,
        "symbols": [
            {
                "id": "A",
                "name": "Ace",
                "display": "A",
                "category": "premium",
                "is_wild": False,
                "is_scatter": False,
            },
            {
                "id": "K",
                "name": "King",
                "display": "K",
                "category": "regular",
                "is_wild": False,
                "is_scatter": False,
            },
            {
                "id": "WILD",
                "name": "Wild",
                "display": "W",
                "category": "wild",
                "is_wild": True,
                "is_scatter": False,
            },
            {
                "id": "SCATTER",
                "name": "Scatter",
                "display": "S",
                "category": "scatter",
                "is_wild": False,
                "is_scatter": True,
            },
        ],
        "reel_strips": [
            ["A", "K", "WILD", "SCATTER"],
            ["K", "A", "SCATTER", "WILD"],
            ["A", "K", "K", "SCATTER"],
            ["K", "WILD", "A", "SCATTER"],
            ["A", "K", "SCATTER", "WILD"],
        ],
        "paylines": [
            {"id": "top", "rows": [0, 0, 0, 0, 0], "name": "Top"},
            {"id": "middle", "rows": [1, 1, 1, 1, 1], "name": "Middle"},
            {"id": "bottom", "rows": [2, 2, 2, 2, 2], "name": "Bottom"},
        ],
        "line_paytable": {
            "A": {"3": 5, "4": 15, "5": 50},
            "K": {"3": 2, "4": 5, "5": 20},
            "WILD": {"3": 10, "4": 25, "5": 100},
        },
        "scatter_paytable": {"3": 2, "4": 10, "5": 50},
        "wild": {"enabled": True, "symbol_id": "WILD", "substitutes_for": ["A", "K"]},
        "scatter": {
            "enabled": True,
            "symbol_id": "SCATTER",
            "payout_basis": "total_bet",
            "pays_anywhere": True,
        },
        "minimum_line_match": 3,
        "default_total_bet": 1.0,
        "target_rtp": 0.96,
        "metadata": {"profile": "configuration-test"},
    }


@pytest.fixture
def micro_config() -> GameConfig:
    """Load the small micro-slot configuration used by core engine tests."""
    return load_game_config(Path("configs/test_micro_slot.json"))


@pytest.fixture
def classic_config() -> GameConfig:
    """Load the medium example configuration for integration-style tests."""
    return load_game_config(Path("configs/classic_medium.json"))
