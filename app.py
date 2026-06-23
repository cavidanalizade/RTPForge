"""Streamlit dashboard for RTPForge."""

from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from rtpforge.config_loader import load_game_config
from rtpforge.metrics import SimulationMetrics, calculate_simulation_metrics
from rtpforge.models import GameConfig, SimulationConfig, ValidationMessage, ValidationSeverity
from rtpforge.reporting import build_analysis_report
from rtpforge.simulator import SimulationResult, run_simulation
from rtpforge.theoretical import TheoreticalAnalysisResult, calculate_theoretical_rtp
from rtpforge.validator import overall_validation_status, validate_game_config
from rtpforge.visualisation import create_convergence_figure, create_payout_distribution_figure

CONFIG_DIR = Path("configs")


@dataclass(frozen=True, slots=True)
class SidebarControls:
    """User-selected analysis controls."""

    total_bet: float
    spin_count: int
    random_seed: int
    batch_size: int
    run_requested: bool


def main() -> None:
    """Run the Streamlit app."""
    st.set_page_config(
        page_title="RTPForge",
        page_icon="R",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _apply_theme()

    config_path = _sidebar_config_selector()
    config = load_game_config(config_path)
    controls = _render_sidebar_controls(config)
    theoretical = calculate_theoretical_rtp(config, total_bet=controls.total_bet)
    simulation, metrics = _get_or_run_simulation(config, controls, theoretical)

    validation_messages = validate_game_config(
        config,
        theoretical_result=theoretical,
        simulation_metrics=metrics,
    )
    validation_status = overall_validation_status(validation_messages)
    report = build_analysis_report(
        config=config,
        theoretical_result=theoretical,
        simulation_result=simulation,
        simulation_metrics=metrics,
        validation_messages=validation_messages,
    )

    _render_header(config, config_path, theoretical, validation_status, metrics)

    dashboard_tab, config_tab, model_tab, validation_tab = st.tabs(
        ["Dashboard", "Configuration", "Mathematical Model", "Validation & Export"]
    )

    with dashboard_tab:
        _render_dashboard(config, theoretical, simulation, metrics)

    with config_tab:
        _render_configuration(config)

    with model_tab:
        _render_model_notes()

    with validation_tab:
        _render_validation_and_exports(validation_messages, report, config)


def _apply_theme() -> None:
    """Apply compact dashboard CSS."""
    st.markdown(
        """
<style>
:root {
  --rf-ink: #172033;
  --rf-muted: #657084;
  --rf-border: #d7dde8;
  --rf-surface: #ffffff;
  --rf-subtle: #f5f7fb;
  --rf-accent: #2563eb;
  --rf-teal: #0f766e;
  --rf-good: #16833a;
  --rf-warn: #b7791f;
  --rf-bad: #c2413a;
}
.stApp {
  background: #f7f9fc;
  color: var(--rf-ink);
}
section[data-testid="stSidebar"] {
  background: #ffffff;
  border-right: 1px solid var(--rf-border);
}
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
  color: var(--rf-muted);
}
.block-container {
  max-width: 1440px;
  padding-top: 1.25rem;
  padding-bottom: 2rem;
}
h1, h2, h3 {
  color: var(--rf-ink);
  letter-spacing: 0;
}
.rf-header {
  background: var(--rf-surface);
  border: 1px solid var(--rf-border);
  border-left: 5px solid var(--rf-accent);
  border-radius: 8px;
  padding: 1.05rem 1.15rem;
  margin-bottom: 1rem;
}
.rf-kicker {
  color: var(--rf-muted);
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  margin-bottom: 0.2rem;
}
.rf-title {
  color: var(--rf-ink);
  font-size: 1.75rem;
  font-weight: 760;
  line-height: 1.15;
  margin: 0;
}
.rf-subtitle {
  color: var(--rf-muted);
  font-size: 0.95rem;
  margin-top: 0.35rem;
}
.rf-status-row {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  margin-top: 0.85rem;
}
.rf-badge {
  border-radius: 999px;
  border: 1px solid var(--rf-border);
  background: var(--rf-subtle);
  color: var(--rf-ink);
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.78rem;
  font-weight: 650;
  padding: 0.28rem 0.62rem;
}
.rf-badge.good { border-color: #9bd2ad; color: var(--rf-good); background: #edf8f0; }
.rf-badge.warn { border-color: #e7c985; color: var(--rf-warn); background: #fff8e8; }
.rf-badge.bad { border-color: #edaaa5; color: var(--rf-bad); background: #fff0ef; }
.rf-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.75rem;
  margin-bottom: 0.9rem;
}
.rf-tile {
  background: var(--rf-surface);
  border: 1px solid var(--rf-border);
  border-radius: 8px;
  padding: 0.85rem 0.9rem;
  min-height: 104px;
}
.rf-tile .label {
  color: var(--rf-muted);
  font-size: 0.78rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.rf-tile .value {
  color: var(--rf-ink);
  font-size: 1.55rem;
  font-weight: 760;
  line-height: 1.15;
  margin-top: 0.42rem;
  overflow-wrap: anywhere;
}
.rf-tile .meta {
  color: var(--rf-muted);
  font-size: 0.78rem;
  margin-top: 0.35rem;
}
.rf-tile.accent { border-top: 3px solid var(--rf-accent); }
.rf-tile.teal { border-top: 3px solid var(--rf-teal); }
.rf-tile.warn { border-top: 3px solid var(--rf-warn); }
.rf-tile.bad { border-top: 3px solid var(--rf-bad); }
.rf-panel-title {
  color: var(--rf-ink);
  font-size: 1rem;
  font-weight: 740;
  margin: 1rem 0 0.45rem 0;
}
.rf-muted {
  color: var(--rf-muted);
  font-size: 0.88rem;
}
.rf-model-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.8rem;
}
.rf-model-note {
  background: var(--rf-surface);
  border: 1px solid var(--rf-border);
  border-radius: 8px;
  padding: 0.9rem;
}
.rf-model-note h4 {
  margin: 0 0 0.35rem 0;
  font-size: 0.95rem;
  color: var(--rf-ink);
}
.rf-model-note p, .rf-model-note code {
  color: var(--rf-muted);
  font-size: 0.86rem;
}
div[data-testid="stMetric"] {
  background: var(--rf-surface);
  border: 1px solid var(--rf-border);
  border-radius: 8px;
  padding: 0.75rem;
}
div[data-testid="stDataFrame"] {
  border: 1px solid var(--rf-border);
  border-radius: 8px;
}
.stTabs [data-baseweb="tab-list"] {
  gap: 0.35rem;
  border-bottom: 1px solid var(--rf-border);
}
.stTabs [data-baseweb="tab"] {
  border-radius: 6px 6px 0 0;
  padding: 0.45rem 0.8rem;
}
.stButton > button,
.stDownloadButton > button {
  border-radius: 6px;
  border: 1px solid var(--rf-border);
  font-weight: 700;
}
@media (max-width: 1100px) {
  .rf-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .rf-model-grid { grid-template-columns: 1fr; }
}
@media (max-width: 680px) {
  .rf-grid { grid-template-columns: 1fr; }
  .rf-title { font-size: 1.35rem; }
}
</style>
        """,
        unsafe_allow_html=True,
    )


def _sidebar_config_selector() -> Path:
    """Return the selected configuration path."""
    config_paths = sorted(CONFIG_DIR.glob("*.json"))
    if not config_paths:
        st.error("No JSON configurations found.")
        st.stop()
    st.sidebar.markdown("### Analysis Controls")
    selected_name = st.sidebar.selectbox("Configuration", [path.name for path in config_paths])
    return CONFIG_DIR / selected_name


def _render_sidebar_controls(config: GameConfig) -> SidebarControls:
    """Render sidebar controls and return current values."""
    st.sidebar.divider()
    st.sidebar.markdown("#### Wager Model")
    total_bet = st.sidebar.number_input(
        "Total bet",
        min_value=0.01,
        value=float(config.default_total_bet),
        step=0.5,
        format="%.2f",
    )
    bet_per_line = _format_currency(total_bet / config.active_paylines)
    st.sidebar.caption(f"{config.active_paylines} paylines, bet per line {bet_per_line}")

    st.sidebar.markdown("#### Simulation")
    spin_count = st.sidebar.selectbox("Spins", [10_000, 100_000, 1_000_000], index=0)
    random_seed = st.sidebar.number_input("Random seed", min_value=0, value=42, step=1)
    batch_size = st.sidebar.number_input("Batch size", min_value=1, value=100_000, step=10_000)
    run_requested = st.sidebar.button("Run analysis", type="primary", use_container_width=True)

    st.sidebar.divider()
    st.sidebar.caption("No real-money functions. Results are analytical and educational.")
    return SidebarControls(
        total_bet=float(total_bet),
        spin_count=int(spin_count),
        random_seed=int(random_seed),
        batch_size=int(batch_size),
        run_requested=run_requested,
    )


def _get_or_run_simulation(
    config: GameConfig,
    controls: SidebarControls,
    theoretical: TheoreticalAnalysisResult,
) -> tuple[SimulationResult | None, SimulationMetrics | None]:
    """Return cached simulation results or run a new simulation when requested."""
    analysis_key = (
        config.game_id,
        controls.total_bet,
        controls.spin_count,
        controls.random_seed,
        controls.batch_size,
    )

    if controls.run_requested:
        simulation_config = SimulationConfig(
            spin_count=controls.spin_count,
            random_seed=controls.random_seed,
            batch_size=controls.batch_size,
            total_bet=controls.total_bet,
        )
        with st.spinner("Running simulation"):
            simulation = run_simulation(config, simulation_config)
            metrics = calculate_simulation_metrics(
                simulation,
                theoretical_rtp=theoretical.theoretical_rtp,
            )
        st.session_state["analysis_key"] = analysis_key
        st.session_state["simulation"] = simulation
        st.session_state["metrics"] = metrics

    if st.session_state.get("analysis_key") == analysis_key:
        return st.session_state.get("simulation"), st.session_state.get("metrics")
    return None, None


def _render_header(
    config: GameConfig,
    config_path: Path,
    theoretical: TheoreticalAnalysisResult,
    validation_status: ValidationSeverity,
    metrics: SimulationMetrics | None,
) -> None:
    """Render the dashboard header and status badges."""
    status_tone = _severity_tone(validation_status)
    simulation_label = "Simulation ready" if metrics is not None else "Simulation pending"
    target_label = (
        _format_percent(float(config.target_rtp)) if config.target_rtp is not None else "N/A"
    )
    theoretical_label = _format_percent(theoretical.theoretical_rtp)
    st.markdown(
        f"""
<div class="rf-header">
  <div class="rf-kicker">Probability, Monte Carlo Simulation, and Model Validation</div>
  <div class="rf-title">RTPForge</div>
  <div class="rf-subtitle">{escape(config.name)} · {escape(config_path.name)}</div>
  <div class="rf-status-row">
    <span class="rf-badge {status_tone}">Validation: {escape(validation_status.value)}</span>
    <span class="rf-badge">Target RTP: {escape(target_label)}</span>
    <span class="rf-badge">Theoretical RTP: {escape(theoretical_label)}</span>
    <span class="rf-badge">{escape(simulation_label)}</span>
  </div>
</div>
        """,
        unsafe_allow_html=True,
    )


def _render_dashboard(
    config: GameConfig,
    theoretical: TheoreticalAnalysisResult,
    simulation: SimulationResult | None,
    metrics: SimulationMetrics | None,
) -> None:
    """Render top-level quantitative metrics and charts."""
    target_rtp = (
        _format_percent(float(config.target_rtp)) if config.target_rtp is not None else "N/A"
    )
    simulated_rtp = _format_percent(metrics.simulated_rtp) if metrics is not None else "Pending"
    deviation = (
        _format_signed_percent(metrics.rtp_deviation)
        if metrics is not None and metrics.rtp_deviation is not None
        else "N/A"
    )
    hit_frequency = _format_percent(metrics.hit_frequency) if metrics is not None else "Pending"
    volatility = metrics.volatility if metrics is not None else "N/A"
    max_win = f"{metrics.maximum_win_multiplier:.2f}x" if metrics is not None else "N/A"

    _render_metric_grid(
        [
            ("Target RTP", target_rtp, "Configuration metadata", "accent"),
            (
                "Theoretical RTP",
                _format_percent(theoretical.theoretical_rtp),
                "Exact EV calculation",
                "teal",
            ),
            ("Simulated RTP", simulated_rtp, "Monte Carlo result", "accent"),
            ("RTP Deviation", deviation, "Simulated minus theoretical", _deviation_tone(metrics)),
            ("House Edge", _format_percent(theoretical.house_edge), "1 - theoretical RTP", "teal"),
            ("Hit Frequency", hit_frequency, "Payout greater than zero", "accent"),
            ("Volatility", volatility, "Project-defined classification", "warn"),
            ("Maximum Win", max_win, "Observed in current simulation", "accent"),
        ]
    )

    st.markdown(
        '<div class="rf-panel-title">Theoretical Contribution</div>',
        unsafe_allow_html=True,
    )
    contribution_df = pd.DataFrame(
        [
            {
                "Component": "Line EV",
                "Expected payout": theoretical.expected_line_payout,
                "RTP contribution": theoretical.line_rtp_contribution,
            },
            {
                "Component": "Scatter EV",
                "Expected payout": theoretical.expected_scatter_payout,
                "RTP contribution": theoretical.scatter_rtp_contribution,
            },
            {
                "Component": "Total",
                "Expected payout": theoretical.expected_payout,
                "RTP contribution": theoretical.theoretical_rtp,
            },
        ]
    )
    st.dataframe(
        contribution_df.style.format(
            {"Expected payout": "{:.6f}", "RTP contribution": "{:.6f}"}
        ),
        hide_index=True,
        use_container_width=True,
    )

    if simulation is None or metrics is None:
        st.info("Simulation metrics will appear after running analysis from the sidebar.")
        return

    st.markdown('<div class="rf-panel-title">Simulation Diagnostics</div>', unsafe_allow_html=True)
    diagnostic_df = pd.DataFrame(
        [
            {"Metric": "Completed spins", "Value": simulation.completed_spins},
            {"Metric": "Total wager", "Value": simulation.total_wager},
            {"Metric": "Total payout", "Value": simulation.total_payout},
            {"Metric": "Average payout per spin", "Value": metrics.average_payout_per_spin},
            {
                "Metric": "Average payout per winning spin",
                "Value": metrics.average_payout_per_winning_spin,
            },
            {
                "Metric": "Payout multiplier std dev",
                "Value": metrics.payout_multiplier_standard_deviation,
            },
            {"Metric": "Standard error", "Value": metrics.standard_error},
            {
                "Metric": "Approx 95% CI",
                "Value": (
                    f"{metrics.confidence_interval_95.lower:.6f} to "
                    f"{metrics.confidence_interval_95.upper:.6f}"
                ),
            },
        ]
    )
    st.dataframe(diagnostic_df, hide_index=True, use_container_width=True)

    chart_columns = st.columns(2)
    chart_columns[0].pyplot(
        create_convergence_figure(
            simulation.convergence,
            theoretical_rtp=theoretical.theoretical_rtp,
        )
    )
    chart_columns[1].pyplot(create_payout_distribution_figure(simulation.payout_bucket_counts))


def _render_configuration(config: GameConfig) -> None:
    """Render configuration tables."""
    st.markdown('<div class="rf-panel-title">Symbols</div>', unsafe_allow_html=True)
    symbols_df = pd.DataFrame([symbol.model_dump() for symbol in config.symbols])
    st.dataframe(symbols_df, hide_index=True, use_container_width=True)

    left_column, right_column = st.columns([1.15, 1])
    with left_column:
        st.markdown('<div class="rf-panel-title">Reel Strips</div>', unsafe_allow_html=True)
        st.dataframe(_reel_strip_table(config), hide_index=True, use_container_width=True)

    with right_column:
        st.markdown('<div class="rf-panel-title">Symbol Frequencies</div>', unsafe_allow_html=True)
        st.dataframe(_symbol_frequency_table(config), hide_index=True, use_container_width=True)

    st.markdown('<div class="rf-panel-title">Paylines</div>', unsafe_allow_html=True)
    st.dataframe(
        pd.DataFrame(
            [
                {"ID": payline.id, "Name": payline.name, "Rows": list(payline.rows)}
                for payline in config.paylines
            ]
        ),
        hide_index=True,
        use_container_width=True,
    )

    paytable_column, behavior_column = st.columns(2)
    with paytable_column:
        st.markdown('<div class="rf-panel-title">Line Paytable</div>', unsafe_allow_html=True)
        st.dataframe(_line_paytable_table(config), hide_index=True, use_container_width=True)
    with behavior_column:
        st.markdown(
            '<div class="rf-panel-title">Special Symbols And Bet Model</div>',
            unsafe_allow_html=True,
        )
        st.json(
            {
                "scatter_paytable": config.scatter_paytable,
                "wild": config.wild.model_dump(),
                "scatter": config.scatter.model_dump(),
                "total_bet": float(config.default_total_bet),
                "active_paylines": config.active_paylines,
                "bet_per_line": config.bet_per_line(),
            }
        )


def _render_model_notes() -> None:
    """Render concise mathematical model notes."""
    st.markdown(
        """
<div class="rf-model-grid">
  <div class="rf-model-note">
    <h4>Expected Value</h4>
    <p><code>EV = sum(probability_of_outcome * payout_of_outcome)</code></p>
  </div>
  <div class="rf-model-note">
    <h4>RTP</h4>
    <p><code>RTP = expected_payout_per_spin / total_bet</code></p>
  </div>
  <div class="rf-model-note">
    <h4>Line Wins</h4>
    <p>Lines are evaluated left to right. Wilds substitute only for configured
    regular symbols, and one line returns one highest-paying interpretation.</p>
  </div>
  <div class="rf-model-note">
    <h4>Scatter Wins</h4>
    <p>Scatter EV uses reel-level visible scatter-count distributions and
    dynamic programming instead of independent-cell assumptions.</p>
  </div>
  <div class="rf-model-note">
    <h4>Confidence Intervals</h4>
    <p>Intervals are approximate normal intervals over payout multiplier means.
    Skewed or rare-event distributions need larger samples.</p>
  </div>
  <div class="rf-model-note">
    <h4>Volatility</h4>
    <p>Volatility labels are project-defined heuristics based on simulated payout
    multiplier standard deviation.</p>
  </div>
</div>
        """,
        unsafe_allow_html=True,
    )


def _render_validation_and_exports(
    messages: list[ValidationMessage],
    report: dict[str, Any],
    config: GameConfig,
) -> None:
    """Render structured validation messages and report downloads."""
    counts = _validation_counts(messages)
    _render_metric_grid(
        [
            ("Pass", str(counts[ValidationSeverity.PASS]), "Validation checks", "teal"),
            ("Warning", str(counts[ValidationSeverity.WARNING]), "Review recommended", "warn"),
            ("Fail", str(counts[ValidationSeverity.FAIL]), "Blocking issues", "bad"),
            ("Messages", str(len(messages)), "Total structured messages", "accent"),
        ]
    )

    messages_df = pd.DataFrame(
        [
            {
                "Severity": message.severity.value,
                "Code": message.code,
                "Title": message.title,
                "Description": message.description,
                "Recommendation": message.recommendation or "",
            }
            for message in messages
        ]
    )
    st.dataframe(messages_df, hide_index=True, use_container_width=True)

    st.markdown('<div class="rf-panel-title">Exports</div>', unsafe_allow_html=True)
    export_columns = st.columns([1, 1, 2])
    export_columns[0].download_button(
        "Download JSON",
        data=json.dumps(report, indent=2),
        file_name=f"{config.game_id}_analysis.json",
        mime="application/json",
        use_container_width=True,
    )
    export_columns[1].download_button(
        "Download CSV",
        data=_report_to_csv_text(report),
        file_name=f"{config.game_id}_analysis.csv",
        mime="text/csv",
        use_container_width=True,
    )


def _render_metric_grid(items: list[tuple[str, str, str, str]]) -> None:
    """Render custom metric tiles in a responsive grid."""
    tiles = []
    for label, value, meta, tone in items:
        tiles.append(
            f"""
<div class="rf-tile {escape(tone)}">
  <div class="label">{escape(label)}</div>
  <div class="value">{escape(value)}</div>
  <div class="meta">{escape(meta)}</div>
</div>
            """
        )
    st.markdown(f'<div class="rf-grid">{"".join(tiles)}</div>', unsafe_allow_html=True)


def _reel_strip_table(config: GameConfig) -> pd.DataFrame:
    """Return reel-strip summary rows."""
    return pd.DataFrame(
        [
            {
                "Reel": index + 1,
                "Length": len(strip),
                "Strip": " ".join(strip),
            }
            for index, strip in enumerate(config.reel_strips)
        ]
    )


def _symbol_frequency_table(config: GameConfig) -> pd.DataFrame:
    """Return per-reel symbol frequency rows."""
    rows: list[dict[str, Any]] = []
    for reel_index, strip in enumerate(config.reel_strips):
        for symbol_id in sorted(set(strip)):
            rows.append(
                {
                    "Reel": reel_index + 1,
                    "Symbol": symbol_id,
                    "Count": strip.count(symbol_id),
                    "Probability": strip.count(symbol_id) / len(strip),
                }
            )
    return pd.DataFrame(rows)


def _line_paytable_table(config: GameConfig) -> pd.DataFrame:
    """Return a rectangular line paytable."""
    rows: list[dict[str, Any]] = []
    for symbol_id, payouts in config.line_paytable.items():
        row: dict[str, Any] = {"Symbol": symbol_id}
        for match_count in range(config.minimum_line_match, config.reels + 1):
            row[f"{match_count} reels"] = payouts.get(match_count, "")
        rows.append(row)
    return pd.DataFrame(rows)


def _validation_counts(messages: list[ValidationMessage]) -> dict[ValidationSeverity, int]:
    """Count validation severities."""
    return {
        severity: sum(1 for message in messages if message.severity is severity)
        for severity in ValidationSeverity
    }


def _severity_tone(severity: ValidationSeverity) -> str:
    """Map validation severity to a CSS tone."""
    if severity is ValidationSeverity.PASS:
        return "good"
    if severity is ValidationSeverity.WARNING:
        return "warn"
    return "bad"


def _deviation_tone(metrics: SimulationMetrics | None) -> str:
    """Return a metric tile tone for RTP deviation."""
    if metrics is None or metrics.rtp_deviation is None:
        return "accent"
    if abs(metrics.rtp_deviation) < 0.01:
        return "teal"
    if abs(metrics.rtp_deviation) < 0.03:
        return "warn"
    return "bad"


def _format_percent(value: float | None) -> str:
    """Format a decimal ratio as a percentage string."""
    if value is None:
        return "N/A"
    return f"{value * 100:.4f}%"


def _format_signed_percent(value: float | None) -> str:
    """Format a signed decimal ratio as a percentage string."""
    if value is None:
        return "N/A"
    sign = "+" if value >= 0 else ""
    return f"{sign}{value * 100:.4f}%"


def _format_currency(value: float) -> str:
    """Format a monetary value without implying a real currency."""
    return f"{value:.2f} units"


def _report_to_csv_text(report: dict[str, object]) -> str:
    """Return a simple CSV representation for Streamlit download."""
    rows = ["section,key,value"]

    def walk(prefix: str, value: object) -> None:
        if isinstance(value, dict):
            for child_key, child_value in value.items():
                walk(f"{prefix}.{child_key}" if prefix else str(child_key), child_value)
        else:
            safe = str(value).replace('"', '""')
            rows.append(f'analysis,{prefix},"{safe}"')

    walk("", report)
    return "\n".join(rows)


if __name__ == "__main__":
    main()
