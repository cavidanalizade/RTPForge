"""Tests for JSON configuration loading."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from rtpforge.config_loader import load_game_config, parse_game_config
from rtpforge.exceptions import ConfigurationError


def test_load_game_config_from_json_file(
    tmp_path: Path, valid_config_data: dict[str, Any]
) -> None:
    config_path = tmp_path / "game.json"
    config_path.write_text(json.dumps(valid_config_data), encoding="utf-8")

    config = load_game_config(config_path)

    assert config.game_id == "test_config"
    assert config.active_paylines == 3


def test_missing_configuration_file_raises_configuration_error(tmp_path: Path) -> None:
    with pytest.raises(ConfigurationError, match="does not exist"):
        load_game_config(tmp_path / "missing.json")


def test_invalid_json_raises_configuration_error(tmp_path: Path) -> None:
    config_path = tmp_path / "invalid.json"
    config_path.write_text("{not-json", encoding="utf-8")

    with pytest.raises(ConfigurationError, match="not valid JSON"):
        load_game_config(config_path)


def test_parse_game_config_requires_object() -> None:
    with pytest.raises(ConfigurationError, match="must be a JSON object"):
        parse_game_config(["not", "an", "object"])  # type: ignore[arg-type]


def test_invalid_configuration_raises_configuration_error(
    valid_config_data: dict[str, Any],
) -> None:
    data = dict(valid_config_data)
    data["rows"] = 4

    with pytest.raises(ConfigurationError, match="first release requires exactly 3 rows"):
        parse_game_config(data)
