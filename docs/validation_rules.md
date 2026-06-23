# Validation Rules

The validation layer covers configuration structure, mathematical RTP warnings, and simulation/statistical warnings where result objects are supplied.

## Hard Model Validation

- Game configurations must use five reels and three visible rows.
- Symbol identifiers must be unique.
- Reel strips must be non-empty and contain only defined symbols.
- Paylines must contain one valid row index per reel.
- Line paytable symbols must be defined and reachable on the reels.
- Paytable match counts must be within the reel count.
- Payout multipliers must be non-negative.
- Total bet must be positive.
- Wild configuration must reference a defined wild symbol and explicit substitute symbols.
- Scatter configuration must reference a defined scatter symbol and non-empty scatter paytable.

## Structured Validation Messages

For a loaded `GameConfig`, `validate_game_config` returns messages with:

- `PASS`
- `WARNING`
- `FAIL`

The validator currently reports configuration consistency and early warnings. Later stages will add mathematical warnings for theoretical RTP, simulation deviation, sample size, volatility, and export completeness.
## Mathematical Validation

- Theoretical RTP below 80% returns a warning.
- Theoretical RTP above 100% returns a warning.
- Theoretical RTP target deviation above 2 percentage points returns a warning.
- Target RTP remains metadata and is never forced into calculated RTP.

## Simulation And Statistics Validation

- Confidence intervals are labelled approximate.
- Volatility labels are marked project-defined.
- If theoretical RTP falls outside the simulation 95% confidence interval, validation returns a warning.
