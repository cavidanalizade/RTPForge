"""Structured configuration validation for RTPForge."""

from __future__ import annotations

from collections.abc import Iterable

from rtpforge.constants import EXPECTED_REEL_COUNT, EXPECTED_ROW_COUNT
from rtpforge.metrics import SimulationMetrics
from rtpforge.models import GameConfig, ValidationMessage, ValidationSeverity
from rtpforge.theoretical import TheoreticalAnalysisResult


def validate_game_config(
    config: GameConfig,
    *,
    theoretical_result: TheoreticalAnalysisResult | None = None,
    simulation_metrics: SimulationMetrics | None = None,
) -> list[ValidationMessage]:
    """Return structured validation messages for configuration and analysis results."""
    messages: list[ValidationMessage] = []
    symbols_by_id = {symbol.id: symbol for symbol in config.symbols}
    reel_symbols = {symbol_id for strip in config.reel_strips for symbol_id in strip}
    paytable_symbols = set(config.line_paytable)

    messages.append(
        _message(
            "CFG_REEL_COUNT",
            ValidationSeverity.PASS
            if config.reels == EXPECTED_REEL_COUNT
            else ValidationSeverity.FAIL,
            "Reel count",
            f"Configuration uses {config.reels} reels.",
            f"Use exactly {EXPECTED_REEL_COUNT} reels for the first release.",
        )
    )
    messages.append(
        _message(
            "CFG_ROW_COUNT",
            ValidationSeverity.PASS
            if config.rows == EXPECTED_ROW_COUNT
            else ValidationSeverity.FAIL,
            "Row count",
            f"Configuration uses {config.rows} visible rows.",
            f"Use exactly {EXPECTED_ROW_COUNT} rows for the first release.",
        )
    )

    unknown_reel_symbols = sorted(reel_symbols - set(symbols_by_id))
    messages.append(
        _message(
            "CFG_REEL_SYMBOLS_DEFINED",
            ValidationSeverity.FAIL if unknown_reel_symbols else ValidationSeverity.PASS,
            "Reel symbols defined",
            "All reel strip symbols are defined."
            if not unknown_reel_symbols
            else "Undefined reel strip symbols: " + ", ".join(unknown_reel_symbols),
            "Add missing symbol definitions or remove unknown IDs from reel strips.",
        )
    )

    unused_symbols = sorted(set(symbols_by_id) - reel_symbols)
    if unused_symbols:
        messages.append(
            _message(
                "CFG_UNUSED_SYMBOLS",
                ValidationSeverity.WARNING,
                "Unused symbols",
                "Defined symbols absent from reel strips: " + ", ".join(unused_symbols),
                "Remove unused symbols or place them on at least one reel strip.",
            )
        )

    unreachable_paytable_symbols = sorted(paytable_symbols - reel_symbols)
    messages.append(
        _message(
            "CFG_PAYTABLE_REACHABLE",
            ValidationSeverity.FAIL if unreachable_paytable_symbols else ValidationSeverity.PASS,
            "Paytable symbols reachable",
            "All line paytable symbols appear on at least one reel strip."
            if not unreachable_paytable_symbols
            else "Unreachable line paytable symbols: " + ", ".join(unreachable_paytable_symbols),
            "Remove unreachable paytable entries or add the symbol to reel strips.",
        )
    )

    invalid_paylines = [
        payline.id
        for payline in config.paylines
        if len(payline.rows) != config.reels
        or any(row < 0 or row >= config.rows for row in payline.rows)
    ]
    messages.append(
        _message(
            "CFG_PAYLINES_VALID",
            ValidationSeverity.FAIL if invalid_paylines else ValidationSeverity.PASS,
            "Paylines valid",
            "All paylines have one valid row position per reel."
            if not invalid_paylines
            else "Invalid paylines: " + ", ".join(invalid_paylines),
            "Each payline must contain five row indexes in the range 0 to 2.",
        )
    )

    messages.append(
        _message(
            "CFG_BET_POSITIVE",
            ValidationSeverity.PASS if config.default_total_bet > 0 else ValidationSeverity.FAIL,
            "Default total bet",
            f"Default total bet is {config.default_total_bet}.",
            "Use a positive default total bet.",
        )
    )

    messages.append(_wild_message(config))
    messages.append(_scatter_message(config))

    if config.target_rtp is None:
        messages.append(
            _message(
                "CFG_TARGET_RTP_MISSING",
                ValidationSeverity.WARNING,
                "Target RTP missing",
                "No target RTP metadata is configured.",
                "Add target_rtp as a decimal ratio if the design has a target.",
            )
        )
    elif config.target_rtp > 1:
        messages.append(
            _message(
                "CFG_TARGET_RTP_ABOVE_100",
                ValidationSeverity.WARNING,
                "Target RTP above 100 percent",
                f"Target RTP is {config.target_rtp:.6f}.",
                "Confirm that target_rtp is a decimal ratio, not a whole percentage.",
            )
        )
    else:
        messages.append(
            _message(
                "CFG_TARGET_RTP_PRESENT",
                ValidationSeverity.PASS,
                "Target RTP present",
                f"Target RTP metadata is {config.target_rtp:.6f}.",
                None,
            )
        )

    if theoretical_result is not None:
        messages.extend(_theoretical_messages(config, theoretical_result))
    if simulation_metrics is not None:
        messages.extend(_simulation_messages(simulation_metrics))

    return messages


def overall_validation_status(messages: Iterable[ValidationMessage]) -> ValidationSeverity:
    """Collapse validation messages into a single status."""
    severities = [message.severity for message in messages]
    if ValidationSeverity.FAIL in severities:
        return ValidationSeverity.FAIL
    if ValidationSeverity.WARNING in severities:
        return ValidationSeverity.WARNING
    return ValidationSeverity.PASS


def _wild_message(config: GameConfig) -> ValidationMessage:
    """Summarize wild configuration status."""
    if not config.wild.enabled:
        return _message(
            "CFG_WILD_DISABLED",
            ValidationSeverity.PASS,
            "Wild configuration",
            "Wild behavior is disabled.",
            None,
        )
    return _message(
        "CFG_WILD_VALID",
        ValidationSeverity.PASS,
        "Wild configuration",
        f"Wild symbol {config.wild.symbol_id!r} substitutes for "
        + ", ".join(config.wild.substitutes_for)
        + ".",
        None,
    )


def _scatter_message(config: GameConfig) -> ValidationMessage:
    """Summarize scatter configuration status."""
    if not config.scatter.enabled:
        return _message(
            "CFG_SCATTER_DISABLED",
            ValidationSeverity.PASS,
            "Scatter configuration",
            "Scatter behavior is disabled.",
            None,
        )
    return _message(
        "CFG_SCATTER_VALID",
        ValidationSeverity.PASS,
        "Scatter configuration",
        f"Scatter symbol {config.scatter.symbol_id!r} pays on basis "
        f"{config.scatter.payout_basis!r}.",
        None,
    )


def _theoretical_messages(
    config: GameConfig, theoretical_result: TheoreticalAnalysisResult
) -> list[ValidationMessage]:
    """Return warnings based on analytical RTP outputs."""
    messages: list[ValidationMessage] = []
    theoretical_rtp = theoretical_result.theoretical_rtp
    if theoretical_rtp < 0.80:
        messages.append(
            _message(
                "MATH_RTP_LOW",
                ValidationSeverity.WARNING,
                "Low theoretical RTP",
                f"Theoretical RTP is {theoretical_rtp:.6f}.",
                "Review paytable multipliers, reel frequencies, and bet model assumptions.",
            )
        )
    elif theoretical_rtp > 1.0:
        messages.append(
            _message(
                "MATH_RTP_ABOVE_100",
                ValidationSeverity.WARNING,
                "Theoretical RTP above 100 percent",
                f"Theoretical RTP is {theoretical_rtp:.6f}.",
                "Confirm this is intentional for an educational configuration.",
            )
        )
    else:
        messages.append(
            _message(
                "MATH_RTP_RANGE",
                ValidationSeverity.PASS,
                "Theoretical RTP range",
                f"Theoretical RTP is {theoretical_rtp:.6f}.",
                None,
            )
        )

    if config.target_rtp is not None:
        deviation = theoretical_rtp - float(config.target_rtp)
        severity = ValidationSeverity.WARNING if abs(deviation) > 0.02 else ValidationSeverity.PASS
        messages.append(
            _message(
                "MATH_TARGET_DEVIATION",
                severity,
                "Target RTP deviation",
                f"Theoretical RTP differs from target by {deviation:.6f}.",
                "Treat target RTP as metadata; never force calculated RTP to match it.",
            )
        )
    return messages


def _simulation_messages(simulation_metrics: SimulationMetrics) -> list[ValidationMessage]:
    """Return warnings based on simulation statistics."""
    messages: list[ValidationMessage] = [
        _message(
            "STAT_CONFIDENCE_INTERVAL",
            ValidationSeverity.PASS,
            "Approximate confidence interval",
            "The RTP confidence interval is labelled as an approximate normal interval.",
            "Use larger samples for rare, skewed, or high-volatility configurations.",
        ),
        _message(
            "STAT_VOLATILITY_LABEL",
            ValidationSeverity.PASS,
            "Volatility label",
            "Volatility is labelled as project-defined.",
            None,
        ),
    ]
    if simulation_metrics.rtp_deviation is not None:
        ci = simulation_metrics.confidence_interval_95
        theoretical_rtp = simulation_metrics.simulated_rtp - simulation_metrics.rtp_deviation
        severity = (
            ValidationSeverity.WARNING
            if theoretical_rtp < ci.lower or theoretical_rtp > ci.upper
            else ValidationSeverity.PASS
        )
        messages.append(
            _message(
                "SIM_RTP_CI_CHECK",
                severity,
                "Simulation RTP interval check",
                f"Theoretical RTP {theoretical_rtp:.6f}; 95% CI [{ci.lower:.6f}, "
                f"{ci.upper:.6f}].",
                "Increase spin count before treating a deviation as meaningful.",
            )
        )
    return messages


def _message(
    code: str,
    severity: ValidationSeverity,
    title: str,
    description: str,
    recommendation: str | None,
) -> ValidationMessage:
    """Construct a validation message."""
    return ValidationMessage(
        code=code,
        severity=severity,
        title=title,
        description=description,
        recommendation=recommendation,
    )
