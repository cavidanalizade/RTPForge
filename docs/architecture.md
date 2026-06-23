# Architecture Plan

RTPForge separates configuration, mathematical engine code, analysis, reporting, visualisation, and the Streamlit interface.

## Planned Modules

- `models.py`: Pydantic configuration models and typed domain records.
- `config_loader.py`: JSON loading and conversion into validated models.
- `validator.py`: structured validation messages with PASS, WARNING, and FAIL severities.
- `reel_math.py`: implemented reel-window mechanics; symbol frequency utilities are deferred.
- `slot_engine.py`: implemented seeded single-spin generation and payline extraction.
- `payout_evaluator.py`: implemented shared line, wild, and scatter payout evaluation used by later analysis paths.
- `theoretical.py`: implemented analytical expected-value and RTP calculations.
- `exhaustive.py`: implemented full stop-combination enumeration for small configurations.
- `simulator.py`: implemented batched Monte Carlo simulation with streaming aggregation.
- `metrics.py`: implemented RTP, hit frequency, variance, confidence interval, and derived metrics.
- `volatility.py`: implemented project-defined volatility classification.
- `reporting.py`: implemented JSON and CSV export.
- `visualisation.py`: implemented chart helpers independent of Streamlit callbacks.
- `app.py`: implemented Streamlit dashboard that orchestrates engine modules.

## Dependency Direction

Core mathematical modules must not import Streamlit. The Streamlit application may import the core package.

The payout evaluator will be the single source of payout truth. The theoretical engine, exhaustive analyser, simulator, and tests must call shared evaluator logic rather than duplicating payout rules.

## Implementation Order

1. Repository setup.
2. Pydantic models.
3. Configuration loader.
4. Reel-window mechanics.
5. Payline extraction.
6. Payout evaluator.
7. Micro test configuration.
8. Exhaustive analyser.
9. Analytical theoretical RTP.
10. Analytical-versus-exhaustive tests.
11. Batch simulator.
12. Metrics.
13. Validation expansion.
14. Reporting.
15. Visualisation helpers.
16. Streamlit application.
17. Documentation.
18. Final audit.

Items 1 through 17 are implemented in the current project state. Final audit is performed through tests, linting, app startup verification, and the audit checklist.
