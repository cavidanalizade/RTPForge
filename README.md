# RTPForge

![CI](https://img.shields.io/badge/CI-configured-2563eb)
![Python](https://img.shields.io/badge/python-3.12%2B-2563eb)
![Streamlit](https://img.shields.io/badge/ui-Streamlit-0f766e)
![License](https://img.shields.io/badge/license-educational-lightgrey)

RTPForge is an educational slot mathematics simulator for configurable 5x3 slot-game analysis. It separates configuration, payout evaluation, exact theoretical mathematics, Monte Carlo simulation, statistics, validation, reporting, visualisation, and the Streamlit interface.

RTPForge is an independent educational and analytical project. It does not process real-money transactions, provide wagering services, or represent a certified commercial gaming product.

## Dashboard Preview

![RTPForge dashboard preview](screenshots/rtpforge-dashboard-preview.png)

## Features

- JSON-based five-reel, three-row slot configurations
- Physical reel strips with circular visible-window wraparound
- Configurable paylines, line paytables, wilds, and scatters
- Shared payout evaluator used by simulation, exhaustive analysis, and theory
- Exact exhaustive stop enumeration for small configurations
- Analytical line EV and scatter EV
- Batched Monte Carlo simulation with fixed-seed reproducibility
- RTP, house edge, hit frequency, variance, standard error, and approximate 95% CI
- Project-defined volatility classification
- Structured PASS, WARNING, and FAIL validation messages
- JSON and CSV report exports
- Streamlit quantitative dashboard

## Architecture

Core mathematical modules live under `src/rtpforge/` and do not import Streamlit. The app in `app.py` imports the engine and renders results.

Key modules:

- `models.py`: Pydantic configuration models
- `reel_math.py`: physical reel-window mechanics
- `slot_engine.py`: deterministic spins and payline extraction
- `payout_evaluator.py`: shared line and scatter payout logic
- `exhaustive.py`: full stop-combination enumeration
- `theoretical.py`: exact analytical expected-value calculation
- `simulator.py`: batched Monte Carlo simulation
- `metrics.py`: statistical metrics and approximate confidence intervals
- `validator.py`: structured validation messages
- `reporting.py`: JSON and CSV export payloads
- `visualisation.py`: Matplotlib chart helpers

## Mathematical Methodology

Line expected value enumerates possible symbol sequences across the five reels using physical-strip symbol frequencies. Each sequence is evaluated by the production payout evaluator and weighted by probability.

Scatter expected value does not treat the 15 visible cells as independent. For each reel, RTPForge enumerates all stops, records visible scatter counts in the three-row reel window, and combines reel-level count distributions with dynamic programming.

Theoretical RTP is:

```text
expected_payout_per_spin / total_bet
```

Simulation RTP is:

```text
total_simulated_payout / total_simulated_wager
```

The approximate 95% confidence interval uses:

```text
mean_payout_multiplier +/- 1.96 * standard_error
```

Slot payout distributions can be skewed and heavy-tailed, so the interval is a practical approximation rather than a certification-grade guarantee.

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## Run

```bash
streamlit run app.py
```

## Tests And Linting

```bash
pytest
ruff check .
mypy src app.py
```

## Example Output

Calculated theoretical RTP values from the included configurations:

- `classic_medium.json`: `0.959500`
- `high_volatility.json`: `0.960274`
- `test_micro_slot.json`: `7.844727`

The micro configuration is intentionally tiny and generous so exhaustive verification is easy. It is not a realistic commercial RTP profile.

## Configuration Guide

Configurations live in `configs/`. Each file defines symbols, reel strips, paylines, line paytable, wild behavior, scatter behavior, default total bet, target RTP metadata, and optional metadata.

Line payout multipliers apply to bet per line:

```text
bet_per_line = total_bet / active_paylines
```

Scatter payout multipliers currently apply to total bet in the included configurations.

## Deployment

For Streamlit Community Cloud, point the app entry to:

```text
app.py
```

Install dependencies from `pyproject.toml` or `requirements.txt`.

## Limitations

- This is not certified game mathematics.
- Example configurations are educational and are not certified commercial games.
- Volatility labels are project-defined heuristics.
- Confidence intervals use a normal approximation and may be weak for rare-event payouts.
- Exhaustive enumeration is intended only for small configurations.
- Simulation is deterministic for fixed seed and configuration, but it remains Monte Carlo estimation.
