# Final Mathematical Audit

Audit date: 2026-06-24

## Configuration

- All reel symbols are checked by Pydantic model validation.
- Paytable symbols must be defined and reachable on reels.
- Paylines must contain five valid row indexes.
- Bet model is `bet_per_line = total_bet / active_paylines`.

## Slot Engine

- Reel wraparound uses the documented convention.
- Visible windows use reel-major orientation: `window[reel_index][row_index]`.
- Fixed seeds are reproducible in tests.

## Payouts

- Line wins are evaluated left to right.
- Wild substitution chooses the highest single monetary payout.
- One payline is not double-counted.
- Scatter and line payouts are combined in `evaluate_spin_payout`.

## Theoretical Mathematics

- Line probabilities are based on physical strip frequencies.
- Line outcomes are weighted by probability and evaluated by the shared payout evaluator.
- Scatter dependencies within reels are handled by reel-level visible scatter-count distributions and dynamic programming.
- Analytical RTP matches exhaustive RTP for `test_micro_slot.json` in tests.

## Simulation

- Simulation uses batches and streaming aggregates.
- Batch size does not change final aggregate results for a fixed seed.
- The deterministic 100,000-spin classic example converges within 0.02 RTP of theoretical RTP in tests.
- The tuned classic configuration is covered by a deterministic 100,000-spin theoretical-versus-simulation convergence test.
- Convergence checkpoints use fixed spin targets independent of batch size.

## Statistics

- Hit frequency uses total payout greater than zero.
- Sample variance uses denominator `n - 1`.
- Standard error is `standard_deviation / sqrt(n)`.
- Confidence intervals are labelled approximate.
- Volatility is labelled project-defined.

## UI And Reporting

- Target, theoretical, simulated RTP, and deviation are separate.
- Percentages are formatted as percentages in the app.
- JSON and CSV exports are implemented and tested.
- Validation messages are visible in the app.
- The app contains no real-money transaction, deposit, withdrawal, wallet, or wagering functionality.

## Known Limitations

- Example configurations are educational and not certified commercial math.
- The micro configuration has a very high RTP because it is intentionally small and generous for exact verification.
- Confidence intervals use a normal approximation and can be weak for rare-event distributions.
- Volatility thresholds are project-specific heuristics.
