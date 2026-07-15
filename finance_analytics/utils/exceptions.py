"""Custom exception hierarchy for finance_analytics.

Using specific exception types (instead of letting raw KeyError / ValueError
bubble up) makes failures self-documenting and lets calling code (e.g. the
Streamlit app or the pipeline CLI) catch and handle failure modes precisely.
"""


class FinanceAnalyticsError(Exception):
    """Base class for all package-specific exceptions."""


class DataValidationError(FinanceAnalyticsError):
    """Raised when input data fails schema or business-rule validation."""


class DataNotFoundError(FinanceAnalyticsError):
    """Raised when an expected data file is missing on disk."""


class InsufficientDataError(FinanceAnalyticsError):
    """Raised when there isn't enough data to fit a model reliably."""


class ModelTrainingError(FinanceAnalyticsError):
    """Raised when a model fails to train or converge."""


class ConfigurationError(FinanceAnalyticsError):
    """Raised when configuration values are missing or invalid."""
