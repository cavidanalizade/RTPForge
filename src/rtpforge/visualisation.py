"""Matplotlib visualisation helpers independent of Streamlit."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from matplotlib.figure import Figure

from rtpforge.simulator import PAYOUT_BUCKET_LABELS, ConvergencePoint


def create_convergence_figure(
    convergence: Sequence[ConvergencePoint],
    *,
    theoretical_rtp: float | None = None,
) -> Figure:
    """Create an RTP convergence line chart."""
    figure = Figure(figsize=(7, 3.4), constrained_layout=True, facecolor="#ffffff")
    axis = figure.subplots()
    axis.set_facecolor("#ffffff")
    spins = [point.spins for point in convergence]
    rtps = [point.rtp for point in convergence]
    axis.plot(
        spins,
        rtps,
        marker="o",
        markersize=4,
        linewidth=1.9,
        color="#2563eb",
        label="Simulated RTP",
    )
    if theoretical_rtp is not None:
        axis.axhline(
            theoretical_rtp,
            color="#c2413a",
            linestyle="--",
            linewidth=1.4,
            label="Theoretical RTP",
        )
    axis.set_xlabel("Spins")
    axis.set_ylabel("RTP")
    axis.set_title("RTP Convergence")
    axis.grid(True, color="#d7dde8", alpha=0.65, linewidth=0.8)
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["left", "bottom"]].set_color("#b8c0ce")
    axis.tick_params(colors="#657084")
    axis.legend(frameon=False)
    return figure


def create_payout_distribution_figure(bucket_counts: Mapping[str, int]) -> Figure:
    """Create a payout bucket bar chart."""
    figure = Figure(figsize=(7, 3.4), constrained_layout=True, facecolor="#ffffff")
    axis = figure.subplots()
    axis.set_facecolor("#ffffff")
    labels = list(PAYOUT_BUCKET_LABELS)
    values = [bucket_counts.get(label, 0) for label in labels]
    axis.bar(labels, values, color="#0f766e")
    axis.set_xlabel("Payout multiplier bucket")
    axis.set_ylabel("Spin count")
    axis.set_title("Payout Distribution")
    axis.tick_params(axis="x", rotation=35)
    axis.tick_params(colors="#657084")
    axis.grid(axis="y", color="#d7dde8", alpha=0.65, linewidth=0.8)
    axis.spines[["top", "right"]].set_visible(False)
    axis.spines[["left", "bottom"]].set_color("#b8c0ce")
    return figure
