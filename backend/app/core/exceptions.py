"""Custom application exceptions."""

from typing import Any


class AppException(Exception):
    """Base exception for application errors."""

    def __init__(
        self,
        message: str,
        code: str = "APP_ERROR",
        status_code: int = 400,
        details: dict[str, Any] | list | None = None,
    ) -> None:
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details
        super().__init__(message)


# Authentication exceptions
class AuthenticationError(AppException):
    """Authentication failed."""

    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(
            message=message,
            code="AUTHENTICATION_ERROR",
            status_code=401,
        )


class InvalidCredentialsError(AuthenticationError):
    """Invalid username or password."""

    def __init__(self) -> None:
        super().__init__(message="Invalid email or password")


class TokenExpiredError(AuthenticationError):
    """Token has expired."""

    def __init__(self) -> None:
        super().__init__(message="Token has expired")


class InvalidTokenError(AuthenticationError):
    """Token is invalid."""

    def __init__(self) -> None:
        super().__init__(message="Invalid token")


# Authorization exceptions
class AuthorizationError(AppException):
    """Authorization failed."""

    def __init__(self, message: str = "Access denied") -> None:
        super().__init__(
            message=message,
            code="AUTHORIZATION_ERROR",
            status_code=403,
        )


class InsufficientPermissionsError(AuthorizationError):
    """User does not have required permissions."""

    def __init__(self, required_role: str | None = None) -> None:
        message = "Insufficient permissions"
        if required_role:
            message = f"Required role: {required_role}"
        super().__init__(message=message)


# Resource exceptions
class NotFoundError(AppException):
    """Resource not found."""

    def __init__(self, resource: str, resource_id: str | None = None) -> None:
        message = f"{resource} not found"
        if resource_id:
            message = f"{resource} with ID '{resource_id}' not found"
        super().__init__(
            message=message,
            code="NOT_FOUND",
            status_code=404,
        )


class DocumentNotFoundError(NotFoundError):
    """Document not found."""

    def __init__(self, document_id: str | None = None) -> None:
        super().__init__("Document", document_id)


class ExpenseNotFoundError(NotFoundError):
    """Expense not found."""

    def __init__(self, expense_id: str | None = None) -> None:
        super().__init__("Expense", expense_id)


class UserNotFoundError(NotFoundError):
    """User not found."""

    def __init__(self, user_id: str | None = None) -> None:
        super().__init__("User", user_id)


# Validation exceptions
class ValidationError(AppException):
    """Validation failed."""

    def __init__(
        self,
        message: str = "Validation failed",
        details: dict[str, Any] | list | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=422,
            details=details,
        )


class DuplicateError(AppException):
    """Duplicate resource detected."""

    def __init__(
        self,
        message: str = "Duplicate detected",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code="DUPLICATE_ERROR",
            status_code=409,
            details=details,
        )


# Processing exceptions
class ExtractionError(AppException):
    """Document extraction failed."""

    def __init__(
        self,
        message: str = "Failed to extract data from document",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code="EXTRACTION_ERROR",
            status_code=422,
            details=details,
        )


class StorageError(AppException):
    """Storage operation failed."""

    def __init__(
        self,
        message: str = "Storage operation failed",
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            message=message,
            code="STORAGE_ERROR",
            status_code=500,
            details=details,
        )


class FileTypeError(ValidationError):
    """Invalid file type."""

    def __init__(self, allowed_types: list[str] | None = None) -> None:
        message = "Invalid file type"
        if allowed_types:
            message = f"Invalid file type. Allowed: {', '.join(allowed_types)}"
        super().__init__(message=message)


class FileSizeError(ValidationError):
    """File too large."""

    def __init__(self, max_size_mb: int = 50) -> None:
        super().__init__(message=f"File too large. Maximum size: {max_size_mb}MB")


# External service exceptions
class ExternalServiceError(AppException):
    """External service error."""

    def __init__(
        self,
        service: str,
        message: str = "External service error",
    ) -> None:
        super().__init__(
            message=f"{service}: {message}",
            code="EXTERNAL_SERVICE_ERROR",
            status_code=502,
        )


class LLMServiceError(ExternalServiceError):
    """LLM service error."""

    def __init__(self, message: str = "LLM extraction failed") -> None:
        super().__init__(service="LLM", message=message)
