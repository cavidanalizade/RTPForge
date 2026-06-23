"""Project constants for RTPForge."""

EXPECTED_REEL_COUNT = 5
EXPECTED_ROW_COUNT = 3
DEFAULT_MINIMUM_LINE_MATCH = 3
DEFAULT_MINIMUM_SIMULATION_SPINS = 10_000
DEFAULT_SIMULATION_BATCH_SIZE = 100_000

VALID_SYMBOL_CATEGORIES = frozenset({"regular", "premium", "low", "wild", "scatter"})
SCATTER_PAYOUT_BASES = frozenset({"total_bet", "bet_per_line"})
