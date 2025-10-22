"""
Custom exception classes for the application.

Provides standardized exceptions that map to JSON:API error responses.
All exceptions include proper HTTP status codes and error details.
"""

from typing import Any, Dict, Optional

from fastapi import HTTPException, status


class AuthenticationException(HTTPException):
    """
    Raised when authentication fails.

    HTTP Status: 401 Unauthorized
    Use Cases:
        - Invalid credentials
        - Expired token
        - Malformed token
        - Missing authentication
    """

    def __init__(
        self,
        detail: str = "Authentication failed",
        headers: Optional[Dict[str, str]] = None,
    ):
        """
        Initialize authentication exception.

        Args:
            detail: Error message describing the authentication failure
            headers: Optional HTTP headers (e.g., WWW-Authenticate)
        """
        if headers is None:
            headers = {"WWW-Authenticate": "Bearer"}

        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=detail, headers=headers
        )


class AuthorizationException(HTTPException):
    """
    Raised when a user lacks permission to perform an action.

    HTTP Status: 403 Forbidden
    Use Cases:
        - Missing required permission
        - Attempting to access another user's resource
        - Role-based access denied
        - Business rule violation
    """

    def __init__(
        self, detail: str = "Permission denied", permission: Optional[str] = None
    ):
        """
        Initialize authorization exception.

        Args:
            detail: Error message describing the authorization failure
            permission: Optional permission name that was required
        """
        if permission:
            detail = f"{detail}. Required permission: '{permission}'"

        super().__init__(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


class ValidationException(HTTPException):
    """
    Raised when request data fails validation.

    HTTP Status: 422 Unprocessable Entity
    Use Cases:
        - Invalid field values
        - Missing required fields
        - Data type mismatches
        - Business validation failures
    """

    def __init__(self, detail: str = "Validation error", field: Optional[str] = None):
        """
        Initialize validation exception.

        Args:
            detail: Error message describing the validation failure
            field: Optional field name that failed validation
        """
        if field:
            detail = f"{detail} (field: {field})"

        super().__init__(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail
        )


class ResourceNotFoundException(HTTPException):
    """
    Raised when a requested resource is not found.

    HTTP Status: 404 Not Found
    Use Cases:
        - User not found
        - Task not found
        - Role not found
        - Any entity lookup failure
    """

    def __init__(
        self, resource_type: str = "Resource", resource_id: Optional[Any] = None
    ):
        """
        Initialize resource not found exception.

        Args:
            resource_type: Type of resource (e.g., "User", "Task")
            resource_id: Optional ID of the resource that wasn't found
        """
        if resource_id:
            detail = f"{resource_type} with id '{resource_id}' not found"
        else:
            detail = f"{resource_type} not found"

        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class ResourceConflictException(HTTPException):
    """
    Raised when a resource creation/update conflicts with existing data.

    HTTP Status: 409 Conflict
    Use Cases:
        - Duplicate email address
        - Duplicate slug
        - Unique constraint violations
        - Concurrent modification conflicts
    """

    def __init__(self, detail: str = "Resource conflict", field: Optional[str] = None):
        """
        Initialize resource conflict exception.

        Args:
            detail: Error message describing the conflict
            field: Optional field name that caused the conflict
        """
        if field:
            detail = f"{detail} (field: {field})"

        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=detail)


class DatabaseException(HTTPException):
    """
    Raised when a database operation fails.

    HTTP Status: 500 Internal Server Error
    Use Cases:
        - Database connection failures
        - Transaction failures
        - Constraint violations (unexpected)
        - Database unavailable
    """

    def __init__(self, detail: str = "Database operation failed"):
        """
        Initialize database exception.

        Args:
            detail: Error message (should not expose internal details to client)
        """
        super().__init__(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail
        )


def jsonapi_error_response(
    status_code: int,
    title: str,
    detail: str,
    code: Optional[str] = None,
    source: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """
    Create a JSON:API formatted error response.

    JSON:API Error Format:
        {
            "errors": [{
                "status": "401",
                "code": "AUTHENTICATION_REQUIRED",
                "title": "Authentication Required",
                "detail": "You must be logged in to access this resource",
                "source": {"pointer": "/data/attributes/email"}
            }]
        }

    Args:
        status_code: HTTP status code
        title: Short, human-readable summary of the error
        detail: Detailed explanation of the error
        code: Optional application-specific error code
        source: Optional pointer to the source of the error

    Returns:
        dict: JSON:API formatted error response

    Example:
        >>> error = jsonapi_error_response(
        ...     status_code=401,
        ...     title="Authentication Required",
        ...     detail="Invalid credentials provided",
        ...     code="INVALID_CREDENTIALS"
        ... )
        >>> error["errors"][0]["status"]
        '401'
    """
    error = {"status": str(status_code), "title": title, "detail": detail}

    if code:
        error["code"] = code

    if source:
        error["source"] = source

    return {"errors": [error]}


# Error code constants for consistency
class ErrorCodes:
    """Standard error codes for JSON:API responses."""

    # Authentication (401)
    AUTHENTICATION_REQUIRED = "AUTHENTICATION_REQUIRED"
    INVALID_TOKEN = "INVALID_TOKEN"
    EXPIRED_TOKEN = "EXPIRED_TOKEN"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"

    # Authorization (403)
    PERMISSION_DENIED = "PERMISSION_DENIED"
    RESOURCE_FORBIDDEN = "RESOURCE_FORBIDDEN"

    # Validation (400, 422)
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_ATTRIBUTE = "INVALID_ATTRIBUTE"
    WEAK_PASSWORD = "WEAK_PASSWORD"

    # Resource (404, 409)
    RESOURCE_NOT_FOUND = "RESOURCE_NOT_FOUND"
    RESOURCE_CONFLICT = "RESOURCE_CONFLICT"
    DUPLICATE_EMAIL = "DUPLICATE_EMAIL"
    DUPLICATE_SLUG = "DUPLICATE_SLUG"

    # Server (500)
    INTERNAL_ERROR = "INTERNAL_ERROR"
    DATABASE_ERROR = "DATABASE_ERROR"
