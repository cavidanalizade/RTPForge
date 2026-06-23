"""Tests for visualisation helpers."""

from __future__ import annotations

from rtpforge.simulator import ConvergencePoint
from rtpforge.visualisation import (
    create_convergence_figure,
    create_payout_distribution_figure,
)


def test_visualisation_helpers_create_matplotlib_figures() -> None:
    convergence = (
        ConvergencePoint(spins=1_000, rtp=0.9),
        ConvergencePoint(spins=2_000, rtp=0.95),
    )

    convergence_figure = create_convergence_figure(convergence, theoretical_rtp=0.96)
    distribution_figure = create_payout_distribution_figure({"0x": 10, "1x-2x": 5})

    assert convergence_figure.axes
    assert distribution_figure.axes
