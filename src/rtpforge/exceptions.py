"""Custom exception hierarchy for RTPForge."""


class RTPForgeError(Exception):
    """Base exception for RTPForge errors."""


class ConfigurationError(RTPForgeError):
    """Raised when a configuration file cannot be loaded or validated."""


class InvalidGameStateError(RTPForgeError):
    """Raised when runtime game state is inconsistent."""


class MathematicalValidationError(RTPForgeError):
    """Raised when mathematical validation fails."""


class ExportError(RTPForgeError):
    """Raised when an export operation fails."""
