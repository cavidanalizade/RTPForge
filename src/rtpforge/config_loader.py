"""JSON configuration loading for RTPForge."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from rtpforge.exceptions import ConfigurationError
from rtpforge.models import GameConfig


def load_game_config(path: str | Path) -> GameConfig:
    """Load and validate a game configuration from a JSON file."""
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigurationError(f"configuration file does not exist: {config_path}")
    if not config_path.is_file():
        raise ConfigurationError(f"configuration path is not a file: {config_path}")

    try:
        with config_path.open("r", encoding="utf-8") as file_obj:
            raw_data = json.load(file_obj)
    except json.JSONDecodeError as exc:
        raise ConfigurationError(f"configuration file is not valid JSON: {config_path}") from exc
    except OSError as exc:
        raise ConfigurationError(f"could not read configuration file: {config_path}") from exc

    return parse_game_config(raw_data, source=str(config_path))


def parse_game_config(data: dict[str, Any], *, source: str = "<memory>") -> GameConfig:
    """Convert a parsed JSON dictionary into a validated game configuration."""
    if not isinstance(data, dict):
        raise ConfigurationError(f"configuration data from {source} must be a JSON object")
    try:
        return GameConfig.model_validate(data)
    except ValidationError as exc:
        raise ConfigurationError(f"configuration validation failed for {source}: {exc}") from exc
