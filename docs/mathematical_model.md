# Mathematical Model

RTPForge models a configurable five-reel, three-row slot game for educational analysis.

## Current Model Summary

Each spin will eventually select one stop index per physical reel strip. The visible window convention from the project specification is:

```text
top    = strip[(stop - 1) mod strip_length]
middle = strip[stop]
bottom = strip[(stop + 1) mod strip_length]
```

Paylines are configured as one row index per reel. Line wins are evaluated left to right and paid from a configurable paytable. Scatter wins are counted anywhere in the visible grid and initially use total bet as their payout basis.

The project must distinguish target RTP, theoretical RTP, simulated RTP, RTP deviation, total bet, bet per line, payout multiplier, gross payout, and net player result.

## Implemented Core Mechanics

Visible windows are stored in reel-major orientation:

```text
window[reel_index][row_index]
```

Each reel entry is a three-symbol tuple ordered as `(top, middle, bottom)`. Payline extraction preserves left-to-right reel order by selecting one row index from each of the five reel windows.

Random spin generation uses a caller-supplied NumPy `Generator`. Reusing the same configuration and seed produces the same stop indexes and visible window for this stage's single-spin generation.

## Implemented Payout Assumptions

Line paytable values are multipliers of `bet_per_line`, where:

```text
bet_per_line = total_bet / active_paylines
```

Line wins are evaluated left to right. Matching stops at the first symbol that does not match the current interpretation. A line pays only when the final consecutive match count is explicitly present in that symbol's paytable. The evaluator does not downgrade a five-symbol match to a three-symbol award if the five-symbol key is absent.

Wild behaviour in the current evaluator:

- wild substitution is enabled only when the configuration enables it;
- wild substitutes only for symbols listed in `wild.substitutes_for`;
- wild does not substitute for scatter;
- wild may have its own paytable entry;
- all valid interpretations are considered, but only the single highest monetary payout is returned;
- one payline is not double-counted as several line wins;
- if two interpretations have the same monetary payout, the earlier line-paytable entry remains selected.

Scatter behaviour in the current evaluator:

- visible scatter symbols are counted anywhere in the 5x3 window;
- scatter and line wins can coexist;
- the micro configuration uses total bet as the scatter payout basis;
- if the visible scatter count exceeds the largest configured paytable key, the largest eligible configured award is used.

## Ambiguous Assumptions To Resolve

- Target RTP is represented as a decimal ratio, for example `0.96`, not the percentage value `96`.
- Line paytable values are payout multipliers of bet per line.
- Scatter paytable values are payout multipliers of total bet for the first release.
- A wild symbol may substitute only for explicitly listed non-wild, non-scatter symbols.
- A scatter symbol does not also participate in line wins in the first release.
- The first release is fixed to five reels and three rows.
- Volatility classification is project-defined and will initially be based on simulated payout-multiplier standard deviation.
- Confidence intervals will be approximate normal intervals and documented as imperfect for skewed slot payout distributions.
- Before theoretical RTP work, confirm whether equal-paying wild interpretations should keep paytable order or use an explicit symbol priority.
- Before theoretical RTP work, confirm whether scatter counts above the largest configured key should continue using the largest eligible award.
- Before theoretical RTP work, confirm whether missing higher line match keys should remain strict no-payout cases rather than falling back to lower awards.

## Implemented Exact Theoretical Methodology

Line EV is calculated by enumerating symbol outcomes across the five reels. For each reel, symbol probability is the physical strip frequency divided by reel length. This is valid for top, middle, and bottom payline rows because circular wraparound and uniformly selected stops preserve each symbol's marginal frequency at every fixed row.

Each enumerated line sequence is evaluated by the shared production payout evaluator. The expected line payout is the sum of:

```text
sequence_probability * line_payout
```

Scatter EV uses reel-level visible scatter-count distributions. Within one reel, the three visible rows are dependent, so RTPForge enumerates each stop on that reel and counts visible scatters. Reel-level distributions are then combined by dynamic programming.

The micro configuration is exhaustively enumerated across every physical stop combination and compared against the analytical calculation in the test suite.

## Implemented Simulation And Statistics

The Monte Carlo simulator uses a caller-supplied random seed, sequential NumPy stop generation, and streaming aggregates. It does not store all spin windows or all spin-level payouts. Batch size changes processing chunks but not the final aggregate sequence for a fixed seed.

Primary variance metrics use payout multiplier per spin:

```text
payout_multiplier = gross_payout / total_bet
```

Sample variance uses denominator `n - 1`. Standard error is:

```text
standard_deviation / sqrt(n)
```

The 95% confidence interval is labelled approximate and uses a normal approximation.

Volatility labels are project-defined:

- Low: standard deviation below 3
- Medium: standard deviation from 3 to below 8
- High: standard deviation 8 or greater

## Remaining Limitations

These assumptions remain intentionally visible:

- Equal-paying wild interpretations keep line-paytable order.
- Scatter counts above the largest configured key use the largest eligible award.
- Missing higher line match keys remain strict no-payout cases; the evaluator does not fall back to lower awards.
- Confidence intervals are approximate and may be weak for skewed, rare-event distributions.
