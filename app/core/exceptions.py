"""Domain-specific exceptions. Handlers translate these to user/API responses."""
from __future__ import annotations


class AppException(Exception):
    """Root of all domain errors."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str = "", *, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code:
            self.code = code


class NotFoundError(AppException):
    status_code = 404
    code = "not_found"


class ValidationError(AppException):
    status_code = 422
    code = "validation_error"


class UnauthorizedError(AppException):
    status_code = 401
    code = "unauthorized"


class ForbiddenError(AppException):
    status_code = 403
    code = "forbidden"


class ConflictError(AppException):
    status_code = 409
    code = "conflict"


class RateLimitError(AppException):
    status_code = 429
    code = "rate_limited"


class ExternalAPIError(AppException):
    status_code = 502
    code = "external_api_error"


class EmbeddingError(AppException):
    status_code = 503
    code = "embedding_failure"


class MediaProcessingError(AppException):
    status_code = 422
    code = "media_processing_failed"
