class CalculGeoideError(Exception):
    """Base exception for the application."""


class DataValidationError(CalculGeoideError):
    """Raised when input data do not match the expected schema."""


class DatabaseLockError(CalculGeoideError):
    """Raised when the SQLite database is locked."""


class ModelingError(CalculGeoideError):
    """Raised when interpolation or grid generation fails."""


class ExportError(CalculGeoideError):
    """Raised when a grid export cannot be completed."""


class ReprojectionError(CalculGeoideError):
    """Raised when coordinate reprojection fails."""


class QualityValidationError(CalculGeoideError):
    """Raised when quality control cannot be completed."""
