"""JSON and CSV reporting for RTPForge analysis outputs."""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, is_dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from rtpforge import __version__
from rtpforge.exceptions import ExportError
from rtpforge.metrics import SimulationMetrics
from rtpforge.models import GameConfig, ValidationMessage
from rtpforge.simulator import SimulationResult
from rtpforge.theoretical import TheoreticalAnalysisResult


def build_analysis_report(
    *,
    config: GameConfig,
    theoretical_result: TheoreticalAnalysisResult,
    simulation_result: SimulationResult | None = None,
    simulation_metrics: SimulationMetrics | None = None,
    validation_messages: list[ValidationMessage] | None = None,
) -> dict[str, Any]:
    """Build a JSON-serializable report payload."""
    return {
        "project": "RTPForge",
        "project_version": __version__,
        "timestamp_utc": datetime.now(UTC).isoformat(),
        "configuration": {
            "game_id": config.game_id,
            "name": config.name,
            "version": config.version,
            "rows": config.rows,
            "reels": config.reels,
            "active_paylines": config.active_paylines,
            "default_total_bet": float(config.default_total_bet),
            "bet_per_line": config.bet_per_line(),
            "target_rtp": float(config.target_rtp) if config.target_rtp is not None else None,
        },
        "theoretical": _to_jsonable(theoretical_result),
        "simulation": _to_jsonable(simulation_result) if simulation_result is not None else None,
        "metrics": _to_jsonable(simulation_metrics) if simulation_metrics is not None else None,
        "validation_messages": _to_jsonable(validation_messages or []),
    }


def export_report_json(report: dict[str, Any], path: str | Path) -> Path:
    """Export an analysis report to JSON."""
    output_path = Path(path)
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(_to_jsonable(report), indent=2, sort_keys=True),
            encoding="utf-8",
        )
    except OSError as exc:
        raise ExportError(f"could not export JSON report to {output_path}") from exc
    return output_path


def export_report_csv(report: dict[str, Any], path: str | Path) -> Path:
    """Export an analysis report to a flat key/value CSV file."""
    output_path = Path(path)
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", newline="", encoding="utf-8") as file_obj:
            writer = csv.writer(file_obj)
            writer.writerow(["section", "key", "value"])
            for section, key, value in _flatten_report(report):
                writer.writerow([section, key, value])
    except OSError as exc:
        raise ExportError(f"could not export CSV report to {output_path}") from exc
    return output_path


def _to_jsonable(value: Any) -> Any:
    """Convert dataclasses and Pydantic models into JSON-safe structures."""
    if value is None or isinstance(value, str | int | float | bool):
        return value
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if is_dataclass(value) and not isinstance(value, type):
        return _to_jsonable(asdict(value))
    if isinstance(value, dict):
        return {str(key): _to_jsonable(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_to_jsonable(item) for item in value]
    return str(value)


def _flatten_report(
    report: dict[str, Any], section: str = "root", prefix: str = ""
) -> list[tuple[str, str, Any]]:
    """Flatten nested report content into key/value rows."""
    rows: list[tuple[str, str, Any]] = []
    for key, value in _to_jsonable(report).items():
        row_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            rows.extend(_flatten_report(value, section=section, prefix=row_key))
        elif isinstance(value, list):
            rows.append((section, row_key, json.dumps(value, sort_keys=True)))
        else:
            rows.append((section, row_key, value))
    return rows
