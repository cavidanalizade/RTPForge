"""Tests for structured configuration validation messages."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from rtpforge.models import GameConfig, ValidationSeverity
from rtpforge.theoretical import calculate_theoretical_rtp
from rtpforge.validator import overall_validation_status, validate_game_config


def test_valid_config_produces_pass_overall(valid_config_data: dict[str, Any]) -> None:
    config = GameConfig.model_validate(valid_config_data)

    messages = validate_game_config(config)

    assert overall_validation_status(messages) is ValidationSeverity.PASS
    assert {message.code for message in messages} >= {
        "CFG_REEL_COUNT",
        "CFG_ROW_COUNT",
        "CFG_REEL_SYMBOLS_DEFINED",
        "CFG_PAYTABLE_REACHABLE",
        "CFG_PAYLINES_VALID",
        "CFG_BET_POSITIVE",
        "CFG_WILD_VALID",
        "CFG_SCATTER_VALID",
        "CFG_TARGET_RTP_PRESENT",
    }


def test_unused_symbol_produces_warning(valid_config_data: dict[str, Any]) -> None:
    data = deepcopy(valid_config_data)
    data["symbols"].append(
        {
            "id": "UNUSED",
            "name": "Unused",
            "display": "U",
            "category": "regular",
            "is_wild": False,
            "is_scatter": False,
        }
    )
    config = GameConfig.model_validate(data)

    messages = validate_game_config(config)

    assert overall_validation_status(messages) is ValidationSeverity.WARNING
    assert any(message.code == "CFG_UNUSED_SYMBOLS" for message in messages)


def test_theoretical_validation_warns_about_target_deviation(
    micro_config: GameConfig,
) -> None:
    theoretical = calculate_theoretical_rtp(micro_config)

    messages = validate_game_config(micro_config, theoretical_result=theoretical)

    assert any(message.code == "MATH_TARGET_DEVIATION" for message in messages)
    assert any(message.code == "MATH_RTP_ABOVE_100" for message in messages)
