"""
API dependencies for authentication and database access.

Provides reusable dependencies for:
    - Database session management
    - User authentication (JWT token validation)
    - Permission checking
"""

from typing import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationException
from app.core.security import verify_token
from app.database import get_db
from app.models.user import User

# OAuth2 scheme for JWT token extraction
# tokenUrl is the endpoint where clients can obtain tokens
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    """
    Get the current authenticated user from JWT token.

    Dependency that:
    1. Extracts JWT token from Authorization header
    2. Validates and decodes the token
    3. Loads user from database
    4. Attaches permissions to user object

    Args:
        token: JWT token from Authorization header (Bearer <token>)
        db: Database session

    Returns:
        User: Authenticated user object with permissions attached

    Raises:
        HTTPException: 401 if token is invalid or user not found

    Usage:
        @router.get("/protected")
        def protected_endpoint(current_user: User = Depends(get_current_user)):
            return {"message": f"Hello {current_user.name}"}

    Security Notes:
        - Token must be valid (signature, expiration)
        - User must exist in database
        - Permissions are attached to user object for easy access
        - Use this as base dependency for all protected endpoints
    """
    # Verify and decode token
    try:
        payload = verify_token(token)
    except HTTPException as e:
        # Re-raise authentication errors
        raise e

    # Extract user ID from token
    user_id_str: str = payload.get("sub")
    if user_id_str is None:
        raise AuthenticationException("Invalid token: missing user ID")

    try:
        user_id = int(user_id_str)
    except ValueError:
        raise AuthenticationException("Invalid token: invalid user ID format")

    # Load user from database
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise AuthenticationException("User not found")

    # Attach permissions from token to user object
    # This allows easy permission checking without additional DB queries
    user.permissions = payload.get("permissions", [])

    return user


def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """
    Get current user and verify they are active.

    Extension point for future user status checking.
    Currently just returns the user, but can be extended to check:
        - User account status (active/inactive/suspended)
        - Email verification status
        - Account expiration
        - Other business rules

    Args:
        current_user: Authenticated user from get_current_user

    Returns:
        User: Active authenticated user

    Raises:
        HTTPException: 403 if user account is inactive

    Usage:
        @router.get("/active-only")
        def active_only_endpoint(user: User = Depends(get_current_active_user)):
            return {"message": "Only active users can access this"}
    """
    # Future: Add account status check here
    # if not current_user.is_active:
    #     raise HTTPException(
    #         status_code=status.HTTP_403_FORBIDDEN,
    #         detail="Inactive user account"
    #     )

    return current_user


def require_permission(permission: str):
    """
    Dependency factory to check if user has a specific permission.

    Creates a dependency that verifies the current user has the required permission.
    Permissions are loaded from JWT token and attached to user object.

    Args:
        permission: Required permission name (e.g., "create_tasks")

    Returns:
        Callable: Dependency function that checks permission

    Raises:
        HTTPException: 403 if user lacks required permission

    Usage:
        # Single permission check
        @router.post("/tasks")
        def create_task(
            user: User = Depends(require_permission("create_tasks")),
            db: Session = Depends(get_db)
        ):
            # User has create_tasks permission
            return {"message": "Task created"}

        # Multiple permission checks (user needs both)
        @router.delete("/tasks/{task_id}")
        def delete_task(
            task_id: int,
            user: User = Depends(require_permission("delete_tasks")),
            db: Session = Depends(get_db)
        ):
            # User has delete_tasks permission
            return {"message": "Task deleted"}

    Design Pattern:
        This uses a dependency factory pattern. Each call to require_permission()
        creates a new dependency function with the permission name captured in closure.
    """

    def permission_checker(current_user: User = Depends(get_current_user)) -> User:
        """
        Check if current user has the required permission.

        Args:
            current_user: Authenticated user with permissions attached

        Returns:
            User: User object if permission check passes

        Raises:
            HTTPException: 403 if user lacks permission
        """
        # Check if user has the required permission
        if not hasattr(current_user, "permissions"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: '{permission}' required",
            )

        if permission not in current_user.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: '{permission}' required",
            )

        return current_user

    return permission_checker


def require_any_permission(*permissions: str):
    """
    Dependency factory to check if user has ANY of the specified permissions.

    Similar to require_permission but allows multiple permissions (OR logic).
    User needs at least one of the specified permissions.

    Args:
        *permissions: Variable number of permission names

    Returns:
        Callable: Dependency function that checks permissions

    Raises:
        HTTPException: 403 if user lacks all specified permissions

    Usage:
        # User needs either create_tasks OR assign_tasks
        @router.post("/tasks")
        def create_or_assign_task(
            user: User = Depends(require_any_permission("create_tasks", "assign_tasks")),
            db: Session = Depends(get_db)
        ):
            return {"message": "Task operation allowed"}
    """

    def permission_checker(current_user: User = Depends(get_current_user)) -> User:
        """
        Check if current user has any of the required permissions.

        Args:
            current_user: Authenticated user with permissions attached

        Returns:
            User: User object if any permission check passes

        Raises:
            HTTPException: 403 if user lacks all permissions
        """
        if not hasattr(current_user, "permissions"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: one of {permissions} required",
            )

        # Check if user has any of the required permissions
        user_permissions = set(current_user.permissions)
        required_permissions = set(permissions)

        if not user_permissions.intersection(required_permissions):
            perms_str = ", ".join(permissions)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: one of [{perms_str}] required",
            )

        return current_user

    return permission_checker


# Re-export get_db for convenience
__all__ = [
    "get_db",
    "get_current_user",
    "get_current_active_user",
    "require_permission",
    "require_any_permission",
    "oauth2_scheme",
]
