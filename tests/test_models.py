"""Tests for configuration Pydantic models."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest
from pydantic import ValidationError

from rtpforge.models import GameConfig, SimulationConfig


def test_game_config_accepts_valid_configuration(valid_config_data: dict[str, Any]) -> None:
    config = GameConfig.model_validate(valid_config_data)

    assert config.game_id == "test_config"
    assert config.rows == 3
    assert config.reels == 5
    assert config.active_paylines == 3
    assert config.bet_per_line() == pytest.approx(1.0 / 3.0)
    assert config.line_paytable["A"][3] == pytest.approx(5.0)
    assert config.scatter_paytable[5] == pytest.approx(50.0)


def test_duplicate_symbol_ids_are_rejected(valid_config_data: dict[str, Any]) -> None:
    data = deepcopy(valid_config_data)
    data["symbols"].append(deepcopy(data["symbols"][0]))

    with pytest.raises(ValidationError, match="symbol IDs must be unique"):
        GameConfig.model_validate(data)


def test_unknown_reel_symbol_is_rejected(valid_config_data: dict[str, Any]) -> None:
    data = deepcopy(valid_config_data)
    data["reel_strips"][0][0] = "UNKNOWN"

    with pytest.raises(ValidationError, match="undefined symbols"):
        GameConfig.model_validate(data)


def test_invalid_payline_length_is_rejected(valid_config_data: dict[str, Any]) -> None:
    data = deepcopy(valid_config_data)
    data["paylines"][0]["rows"] = [1, 1, 1, 1]

    with pytest.raises(ValidationError, match="exactly 5 row positions"):
        GameConfig.model_validate(data)


def test_invalid_payline_row_is_rejected(valid_config_data: dict[str, Any]) -> None:
    data = deepcopy(valid_config_data)
    data["paylines"][0]["rows"] = [0, 0, 3, 0, 0]

    with pytest.raises(ValidationError, match="outside 0..2"):
        GameConfig.model_validate(data)


def test_wild_must_not_substitute_for_scatter(valid_config_data: dict[str, Any]) -> None:
    data = deepcopy(valid_config_data)
    data["wild"]["substitutes_for"] = ["A", "SCATTER"]

    with pytest.raises(ValidationError, match="must not include scatter symbols"):
        GameConfig.model_validate(data)


def test_scatter_symbol_must_not_appear_in_line_paytable(valid_config_data: dict[str, Any]) -> None:
    data = deepcopy(valid_config_data)
    data["line_paytable"]["SCATTER"] = {"3": 1}

    with pytest.raises(ValidationError, match="scatter symbol must not appear"):
        GameConfig.model_validate(data)


def test_negative_payout_is_rejected(valid_config_data: dict[str, Any]) -> None:
    data = deepcopy(valid_config_data)
    data["line_paytable"]["A"]["3"] = -1

    with pytest.raises(ValidationError):
        GameConfig.model_validate(data)


def test_simulation_config_enforces_seed_spin_and_batch_limits() -> None:
    config = SimulationConfig(spin_count=10_000, random_seed=7, batch_size=5_000, total_bet=1)

    assert config.random_seed == 7

    with pytest.raises(ValidationError):
        SimulationConfig(spin_count=9_999, random_seed=7, batch_size=1_000, total_bet=1)

    with pytest.raises(ValidationError):
        SimulationConfig(spin_count=10_000, random_seed=-1, batch_size=1_000, total_bet=1)

    config_with_large_batch = SimulationConfig(
        spin_count=10_000,
        random_seed=7,
        batch_size=20_000,
        total_bet=1,
    )
    assert config_with_large_batch.batch_size == 20_000
