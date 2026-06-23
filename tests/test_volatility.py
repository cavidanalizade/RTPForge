"""Tests for project-defined volatility classification."""

from __future__ import annotations

from rtpforge.volatility import classify_volatility


def test_project_defined_volatility_thresholds() -> None:
    assert classify_volatility(2.99) == "Low"
    assert classify_volatility(3.0) == "Medium"
    assert classify_volatility(7.99) == "Medium"
    assert classify_volatility(8.0) == "High"
