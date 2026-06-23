"""Tests for JSON and CSV report exports."""

from __future__ import annotations

import json
from pathlib import Path

from rtpforge.metrics import calculate_simulation_metrics
from rtpforge.models import GameConfig, SimulationConfig
from rtpforge.reporting import build_analysis_report, export_report_csv, export_report_json
from rtpforge.simulator import run_simulation
from rtpforge.theoretical import calculate_theoretical_rtp
from rtpforge.validator import validate_game_config


def test_report_json_and_csv_exports(tmp_path: Path, micro_config: GameConfig) -> None:
    theoretical = calculate_theoretical_rtp(micro_config)
    simulation = run_simulation(
        micro_config,
        SimulationConfig(
            spin_count=10_000,
            random_seed=5,
            batch_size=2_500,
            total_bet=micro_config.default_total_bet,
        ),
    )
    metrics = calculate_simulation_metrics(
        simulation,
        theoretical_rtp=theoretical.theoretical_rtp,
    )
    messages = validate_game_config(
        micro_config,
        theoretical_result=theoretical,
        simulation_metrics=metrics,
    )
    report = build_analysis_report(
        config=micro_config,
        theoretical_result=theoretical,
        simulation_result=simulation,
        simulation_metrics=metrics,
        validation_messages=messages,
    )

    json_path = export_report_json(report, tmp_path / "report.json")
    csv_path = export_report_csv(report, tmp_path / "report.csv")

    parsed = json.loads(json_path.read_text(encoding="utf-8"))
    assert parsed["configuration"]["game_id"] == "test_micro_slot"
    assert parsed["theoretical"]["theoretical_rtp"] == theoretical.theoretical_rtp
    assert csv_path.read_text(encoding="utf-8").startswith("section,key,value")
