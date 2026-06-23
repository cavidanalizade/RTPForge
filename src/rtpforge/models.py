"""Pydantic models for RTPForge configuration."""

from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeFloat,
    PositiveFloat,
    field_validator,
    model_validator,
)

from rtpforge.constants import (
    DEFAULT_MINIMUM_LINE_MATCH,
    DEFAULT_MINIMUM_SIMULATION_SPINS,
    DEFAULT_SIMULATION_BATCH_SIZE,
    EXPECTED_REEL_COUNT,
    EXPECTED_ROW_COUNT,
    SCATTER_PAYOUT_BASES,
    VALID_SYMBOL_CATEGORIES,
)


class ValidationSeverity(StrEnum):
    """Severity for structured validation messages."""

    PASS = "PASS"
    WARNING = "WARNING"
    FAIL = "FAIL"


class ValidationMessage(BaseModel):
    """A structured validation message suitable for UI and reports."""

    model_config = ConfigDict(frozen=True)

    code: str = Field(min_length=1)
    severity: ValidationSeverity
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    recommendation: str | None = None


class Symbol(BaseModel):
    """A configured slot symbol."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    display: str = Field(min_length=1)
    category: str = Field(min_length=1)
    is_wild: bool = False
    is_scatter: bool = False

    @field_validator("id", "name", "display", "category", mode="before")
    @classmethod
    def strip_text(cls, value: str) -> str:
        """Reject blank strings after trimming whitespace."""
        if not isinstance(value, str):
            raise ValueError("value must be a string")
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped

    @field_validator("category")
    @classmethod
    def category_must_be_known(cls, value: str) -> str:
        """Validate the symbol category vocabulary."""
        if value not in VALID_SYMBOL_CATEGORIES:
            allowed = ", ".join(sorted(VALID_SYMBOL_CATEGORIES))
            raise ValueError(f"unknown symbol category {value!r}; expected one of: {allowed}")
        return value

    @model_validator(mode="after")
    def validate_flags(self) -> Symbol:
        """Keep wild and scatter flags consistent with category."""
        if self.is_wild and self.is_scatter:
            raise ValueError("a symbol cannot be both wild and scatter")
        if self.is_wild != (self.category == "wild"):
            raise ValueError(
                "wild symbols must use category 'wild' and category 'wild' must be wild"
            )
        if self.is_scatter != (self.category == "scatter"):
            raise ValueError(
                "scatter symbols must use category 'scatter' and category 'scatter' must be scatter"
            )
        return self


class Payline(BaseModel):
    """A payline represented by one row index per reel."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(min_length=1)
    rows: tuple[int, ...] = Field(min_length=1)
    name: str | None = None

    @field_validator("id", mode="before")
    @classmethod
    def strip_id(cls, value: str) -> str:
        """Reject blank payline IDs."""
        if not isinstance(value, str):
            raise ValueError("payline id must be a string")
        stripped = value.strip()
        if not stripped:
            raise ValueError("payline id must not be blank")
        return stripped

    @field_validator("name", mode="before")
    @classmethod
    def strip_optional_name(cls, value: str | None) -> str | None:
        """Normalize optional payline names."""
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("payline name must be a string")
        stripped = value.strip()
        return stripped or None


class WildConfig(BaseModel):
    """Wild-symbol behavior configured for the first RTPForge release."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = False
    symbol_id: str | None = None
    substitutes_for: tuple[str, ...] = Field(default_factory=tuple)

    @field_validator("symbol_id", mode="before")
    @classmethod
    def strip_symbol_id(cls, value: str | None) -> str | None:
        """Normalize an optional wild symbol identifier."""
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("wild symbol_id must be a string")
        stripped = value.strip()
        if not stripped:
            raise ValueError("wild symbol_id must not be blank")
        return stripped

    @field_validator("substitutes_for", mode="before")
    @classmethod
    def normalize_substitutes(cls, value: list[str] | tuple[str, ...] | None) -> tuple[str, ...]:
        """Normalize substitute symbol IDs."""
        if value is None:
            return tuple()
        normalized: list[str] = []
        for item in value:
            if not isinstance(item, str):
                raise ValueError("wild substitute symbol IDs must be strings")
            stripped = item.strip()
            if not stripped:
                raise ValueError("wild substitute symbol IDs must not be blank")
            normalized.append(stripped)
        return tuple(normalized)

    @model_validator(mode="after")
    def validate_enabled_config(self) -> WildConfig:
        """Require explicit behavior whenever wilds are enabled."""
        if self.enabled and self.symbol_id is None:
            raise ValueError("enabled wild configuration requires symbol_id")
        if self.enabled and not self.substitutes_for:
            raise ValueError("enabled wild configuration requires substitutes_for")
        return self


class ScatterConfig(BaseModel):
    """Scatter-symbol behavior configured for the first RTPForge release."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    enabled: bool = False
    symbol_id: str | None = None
    payout_basis: Literal["total_bet", "bet_per_line"] = "total_bet"
    pays_anywhere: bool = True

    @field_validator("symbol_id", mode="before")
    @classmethod
    def strip_symbol_id(cls, value: str | None) -> str | None:
        """Normalize an optional scatter symbol identifier."""
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("scatter symbol_id must be a string")
        stripped = value.strip()
        if not stripped:
            raise ValueError("scatter symbol_id must not be blank")
        return stripped

    @field_validator("payout_basis")
    @classmethod
    def payout_basis_must_be_known(cls, value: str) -> str:
        """Validate the scatter payout basis."""
        if value not in SCATTER_PAYOUT_BASES:
            allowed = ", ".join(sorted(SCATTER_PAYOUT_BASES))
            raise ValueError(f"unknown scatter payout basis {value!r}; expected one of: {allowed}")
        return value

    @model_validator(mode="after")
    def validate_enabled_config(self) -> ScatterConfig:
        """Require explicit scatter symbol information when enabled."""
        if self.enabled and self.symbol_id is None:
            raise ValueError("enabled scatter configuration requires symbol_id")
        return self


class GameConfig(BaseModel):
    """Complete slot game configuration."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    game_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    rows: int = EXPECTED_ROW_COUNT
    reels: int = EXPECTED_REEL_COUNT
    symbols: tuple[Symbol, ...] = Field(min_length=1)
    reel_strips: tuple[tuple[str, ...], ...] = Field(min_length=1)
    paylines: tuple[Payline, ...] = Field(min_length=1)
    line_paytable: dict[str, dict[int, NonNegativeFloat]] = Field(min_length=1)
    scatter_paytable: dict[int, NonNegativeFloat] = Field(default_factory=dict)
    wild: WildConfig = Field(default_factory=WildConfig)
    scatter: ScatterConfig = Field(default_factory=ScatterConfig)
    minimum_line_match: int = DEFAULT_MINIMUM_LINE_MATCH
    default_total_bet: PositiveFloat
    target_rtp: PositiveFloat | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("game_id", "name", "version", mode="before")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        """Reject blank required strings after trimming whitespace."""
        if not isinstance(value, str):
            raise ValueError("value must be a string")
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped

    @field_validator("rows")
    @classmethod
    def rows_must_match_first_release(cls, value: int) -> int:
        """The first release models only a 5x3 game."""
        if value != EXPECTED_ROW_COUNT:
            raise ValueError(f"first release requires exactly {EXPECTED_ROW_COUNT} rows")
        return value

    @field_validator("reels")
    @classmethod
    def reels_must_match_first_release(cls, value: int) -> int:
        """The first release models only a 5x3 game."""
        if value != EXPECTED_REEL_COUNT:
            raise ValueError(f"first release requires exactly {EXPECTED_REEL_COUNT} reels")
        return value

    @field_validator("reel_strips", mode="before")
    @classmethod
    def normalize_reel_strips(
        cls, value: list[list[str]] | tuple[tuple[str, ...], ...]
    ) -> tuple[tuple[str, ...], ...]:
        """Normalize reel strips and reject blank symbols."""
        normalized: list[tuple[str, ...]] = []
        for reel in value:
            strip: list[str] = []
            for symbol_id in reel:
                if not isinstance(symbol_id, str):
                    raise ValueError("reel strip entries must be symbol IDs")
                stripped = symbol_id.strip()
                if not stripped:
                    raise ValueError("reel strip entries must not be blank")
                strip.append(stripped)
            normalized.append(tuple(strip))
        return tuple(normalized)

    @model_validator(mode="after")
    def validate_configuration(self) -> GameConfig:
        """Validate cross-field configuration consistency."""
        symbol_ids = [symbol.id for symbol in self.symbols]
        symbol_id_set = set(symbol_ids)
        if len(symbol_ids) != len(symbol_id_set):
            raise ValueError("symbol IDs must be unique")

        if len(self.reel_strips) != self.reels:
            raise ValueError(f"configuration requires exactly {self.reels} reel strips")
        for index, strip in enumerate(self.reel_strips):
            if not strip:
                raise ValueError(f"reel strip {index} must not be empty")
            unknown = sorted(set(strip) - symbol_id_set)
            if unknown:
                raise ValueError(f"reel strip {index} uses undefined symbols: {', '.join(unknown)}")

        reel_symbol_ids = {symbol_id for strip in self.reel_strips for symbol_id in strip}

        payline_ids = [payline.id for payline in self.paylines]
        if len(payline_ids) != len(set(payline_ids)):
            raise ValueError("payline IDs must be unique")
        for payline in self.paylines:
            if len(payline.rows) != self.reels:
                raise ValueError(
                    f"payline {payline.id!r} must contain exactly {self.reels} row positions"
                )
            invalid_rows = [row for row in payline.rows if row < 0 or row >= self.rows]
            if invalid_rows:
                raise ValueError(
                    f"payline {payline.id!r} uses rows outside 0..{self.rows - 1}: {invalid_rows}"
                )

        if self.minimum_line_match < 1 or self.minimum_line_match > self.reels:
            raise ValueError("minimum_line_match must be between 1 and the reel count")

        self._validate_line_paytable(symbol_id_set, reel_symbol_ids)
        self._validate_wild_config(symbol_id_set)
        self._validate_scatter_config(symbol_id_set, reel_symbol_ids)
        self._validate_target_rtp()
        return self

    def _validate_line_paytable(self, symbol_id_set: set[str], reel_symbol_ids: set[str]) -> None:
        """Validate line paytable references and match counts."""
        scatter_symbol_id = self.scatter.symbol_id if self.scatter.enabled else None
        for symbol_id, payouts in self.line_paytable.items():
            if symbol_id not in symbol_id_set:
                raise ValueError(f"line paytable references undefined symbol {symbol_id!r}")
            if symbol_id not in reel_symbol_ids:
                raise ValueError(f"line paytable symbol {symbol_id!r} is not reachable on reels")
            if scatter_symbol_id is not None and symbol_id == scatter_symbol_id:
                raise ValueError("scatter symbol must not appear in the line paytable")
            if not payouts:
                raise ValueError(f"line paytable for {symbol_id!r} must not be empty")
            for match_count in payouts:
                if match_count < self.minimum_line_match or match_count > self.reels:
                    raise ValueError(
                        f"line paytable match count {match_count} for {symbol_id!r} "
                        f"must be between {self.minimum_line_match} and {self.reels}"
                    )

    def _validate_wild_config(self, symbol_id_set: set[str]) -> None:
        """Validate wild symbol references."""
        if not self.wild.enabled:
            return

        wild_symbol_id = self.wild.symbol_id
        if wild_symbol_id not in symbol_id_set:
            raise ValueError(f"wild configuration references undefined symbol {wild_symbol_id!r}")

        symbols_by_id = {symbol.id: symbol for symbol in self.symbols}
        wild_symbol = symbols_by_id[wild_symbol_id]
        if not wild_symbol.is_wild:
            raise ValueError(f"wild configuration symbol {wild_symbol_id!r} is not marked as wild")

        duplicate_substitutes = _find_duplicates(self.wild.substitutes_for)
        if duplicate_substitutes:
            raise ValueError(
                "wild substitutes_for contains duplicates: " + ", ".join(duplicate_substitutes)
            )

        for substitute_id in self.wild.substitutes_for:
            if substitute_id not in symbol_id_set:
                raise ValueError(
                    f"wild substitutes_for references undefined symbol {substitute_id!r}"
                )
            substitute = symbols_by_id[substitute_id]
            if substitute.is_wild:
                raise ValueError("wild substitutes_for must not include wild symbols")
            if substitute.is_scatter:
                raise ValueError("wild substitutes_for must not include scatter symbols")

    def _validate_scatter_config(self, symbol_id_set: set[str], reel_symbol_ids: set[str]) -> None:
        """Validate scatter symbol references and paytable."""
        if not self.scatter.enabled:
            if self.scatter_paytable:
                raise ValueError("scatter_paytable requires scatter.enabled to be true")
            return

        scatter_symbol_id = self.scatter.symbol_id
        if scatter_symbol_id not in symbol_id_set:
            raise ValueError(
                f"scatter configuration references undefined symbol {scatter_symbol_id!r}"
            )
        if scatter_symbol_id not in reel_symbol_ids:
            raise ValueError(f"scatter symbol {scatter_symbol_id!r} is not reachable on reels")

        symbols_by_id = {symbol.id: symbol for symbol in self.symbols}
        scatter_symbol = symbols_by_id[scatter_symbol_id]
        if not scatter_symbol.is_scatter:
            raise ValueError(
                f"scatter configuration symbol {scatter_symbol_id!r} is not marked as scatter"
            )
        if not self.scatter_paytable:
            raise ValueError("enabled scatter configuration requires scatter_paytable")
        for count in self.scatter_paytable:
            if count < 1 or count > self.reels * self.rows:
                raise ValueError(
                    f"scatter paytable count {count} must be between 1 and {self.reels * self.rows}"
                )

    def _validate_target_rtp(self) -> None:
        """Validate target RTP scale."""
        if self.target_rtp is not None and self.target_rtp > 2:
            raise ValueError("target_rtp must be a decimal ratio, for example 0.96")

    @property
    def active_paylines(self) -> int:
        """Return the configured active payline count."""
        return len(self.paylines)

    def bet_per_line(self, total_bet: float | None = None) -> float:
        """Calculate bet per line from a total bet."""
        wager = self.default_total_bet if total_bet is None else total_bet
        if wager <= 0:
            raise ValueError("total bet must be positive")
        return float(wager) / self.active_paylines


class SimulationConfig(BaseModel):
    """Configuration for a future Monte Carlo simulation run."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    spin_count: int = Field(ge=DEFAULT_MINIMUM_SIMULATION_SPINS)
    random_seed: int = Field(ge=0)
    batch_size: int = Field(default=DEFAULT_SIMULATION_BATCH_SIZE, gt=0)
    total_bet: PositiveFloat


def _find_duplicates(values: tuple[str, ...]) -> list[str]:
    """Return duplicate string values in first-seen order."""
    seen: set[str] = set()
    duplicates: list[str] = []
    for value in values:
        if value in seen and value not in duplicates:
            duplicates.append(value)
        seen.add(value)
    return duplicates
