"""
Authorization examples - demonstrates permission enforcement.

These endpoints show how to use permission dependencies in practice.
They serve as reference implementations for Sprint 4 (Task Management).
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import (get_current_user, get_db, require_any_permission,
                          require_permission)
from app.models.user import User
from app.schemas.jsonapi import JSONAPIResponse

router = APIRouter()


@router.get("/examples/public", response_model=dict)
def public_endpoint():
    """
    Public endpoint - no authentication required.

    **Authentication**: None
    **Permission**: None

    **Response**: Simple message

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/examples/public
    ```

    **Use Case**:
        - Health checks
        - Public documentation
        - Landing pages
    """
    return {
        "message": "This is a public endpoint. No authentication required.",
        "access_level": "public",
    }


@router.get("/examples/authenticated", response_model=dict)
def authenticated_endpoint(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """
    Authenticated endpoint - requires valid JWT token.

    **Authentication**: Required
    **Permission**: None (any authenticated user)

    **Response**: Message with user information

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/examples/authenticated \\
      -H "Authorization: Bearer <token>"
    ```

    **Use Case**:
        - User dashboards
        - Profile pages
        - Any endpoint requiring authentication but no specific permission
    """
    return {
        "message": f"Hello {current_user.name}! You are authenticated.",
        "access_level": "authenticated",
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
        },
    }


@router.get("/examples/create-tasks-only", response_model=dict)
def create_tasks_permission_endpoint(
    current_user: User = Depends(require_permission("create_tasks")),
    db: Session = Depends(get_db),
):
    """
    Requires 'create_tasks' permission.

    **Authentication**: Required
    **Permission**: `create_tasks`

    **Response**: Message confirming permission

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/examples/create-tasks-only \\
      -H "Authorization: Bearer <token>"
    ```

    **Errors**:
        - 401: Not authenticated
        - 403: Missing create_tasks permission

    **Use Case**:
        - Task creation endpoints
        - Any operation requiring task creation ability
    """
    return {
        "message": f"Hello {current_user.name}! You have 'create_tasks' permission.",
        "access_level": "create_tasks",
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "permissions": current_user.permissions,
        },
    }


@router.get("/examples/assign-tasks-only", response_model=dict)
def assign_tasks_permission_endpoint(
    current_user: User = Depends(require_permission("assign_tasks")),
    db: Session = Depends(get_db),
):
    """
    Requires 'assign_tasks' permission.

    **Authentication**: Required
    **Permission**: `assign_tasks`

    **Response**: Message confirming permission

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/examples/assign-tasks-only \\
      -H "Authorization: Bearer <token>"
    ```

    **Errors**:
        - 401: Not authenticated
        - 403: Missing assign_tasks permission

    **Use Case**:
        - Task assignment endpoints
        - Reassigning tasks to other users
    """
    return {
        "message": f"Hello {current_user.name}! You have 'assign_tasks' permission.",
        "access_level": "assign_tasks",
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "permissions": current_user.permissions,
        },
    }


@router.get("/examples/delete-tasks-only", response_model=dict)
def delete_tasks_permission_endpoint(
    current_user: User = Depends(require_permission("delete_tasks")),
    db: Session = Depends(get_db),
):
    """
    Requires 'delete_tasks' permission.

    **Authentication**: Required
    **Permission**: `delete_tasks`

    **Response**: Message confirming permission

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/examples/delete-tasks-only \\
      -H "Authorization: Bearer <token>"
    ```

    **Errors**:
        - 401: Not authenticated
        - 403: Missing delete_tasks permission

    **Use Case**:
        - Task deletion endpoints
        - Permanent removal operations
    """
    return {
        "message": f"Hello {current_user.name}! You have 'delete_tasks' permission.",
        "access_level": "delete_tasks",
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "permissions": current_user.permissions,
        },
    }


@router.get("/examples/admin-only", response_model=dict)
def admin_only_endpoint(
    current_user: User = Depends(require_permission("manage_users")),
    db: Session = Depends(get_db),
):
    """
    Requires 'manage_users' permission (admin only).

    **Authentication**: Required
    **Permission**: `manage_users`

    **Response**: Message confirming admin access

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/examples/admin-only \\
      -H "Authorization: Bearer <token>"
    ```

    **Errors**:
        - 401: Not authenticated
        - 403: Missing manage_users permission

    **Use Case**:
        - Admin panels
        - User management
        - Role management
        - System configuration
    """
    return {
        "message": f"Hello {current_user.name}! You are an administrator.",
        "access_level": "admin",
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "permissions": current_user.permissions,
        },
    }


@router.get("/examples/manager-or-admin", response_model=dict)
def manager_or_admin_endpoint(
    current_user: User = Depends(
        require_any_permission("create_tasks", "manage_users")
    ),
    db: Session = Depends(get_db),
):
    """
    Requires either 'create_tasks' OR 'manage_users' permission.

    **Authentication**: Required
    **Permission**: `create_tasks` OR `manage_users` (either one)

    **Response**: Message confirming access

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/examples/manager-or-admin \\
      -H "Authorization: Bearer <token>"
    ```

    **Errors**:
        - 401: Not authenticated
        - 403: Missing both permissions

    **Use Case**:
        - Operations that managers and admins can perform
        - Viewing reports
        - Dashboard access
    """
    return {
        "message": f"Hello {current_user.name}! You are a manager or administrator.",
        "access_level": "manager_or_admin",
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "permissions": current_user.permissions,
        },
    }


@router.get("/examples/view-all-tasks", response_model=dict)
def view_all_tasks_endpoint(
    current_user: User = Depends(require_permission("view_all_tasks")),
    db: Session = Depends(get_db),
):
    """
    Requires 'view_all_tasks' permission (admin only).

    **Authentication**: Required
    **Permission**: `view_all_tasks`

    **Response**: Message confirming permission

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/examples/view-all-tasks \\
      -H "Authorization: Bearer <token>"
    ```

    **Errors**:
        - 401: Not authenticated
        - 403: Missing view_all_tasks permission

    **Use Case**:
        - Admin dashboards
        - System-wide task views
        - Reporting and analytics
    """
    return {
        "message": f"Hello {current_user.name}! You can view all tasks in the system.",
        "access_level": "view_all_tasks",
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "permissions": current_user.permissions,
        },
    }


@router.get("/examples/my-permissions", response_model=dict)
def my_permissions_endpoint(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """
    Get current user's permissions.

    **Authentication**: Required
    **Permission**: None

    **Response**: List of user's permissions

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/examples/my-permissions \\
      -H "Authorization: Bearer <token>"
    ```

    **Use Case**:
        - Debugging
        - User self-service
        - Frontend permission checks
        - Help/support requests
    """
    return {
        "message": f"Hello {current_user.name}! Here are your permissions.",
        "user": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
            "permissions": current_user.permissions,
        },
        "permission_details": {
            "total_permissions": len(current_user.permissions),
            "can_create_tasks": "create_tasks" in current_user.permissions,
            "can_assign_tasks": "assign_tasks" in current_user.permissions,
            "can_delete_tasks": "delete_tasks" in current_user.permissions,
            "can_view_all_tasks": "view_all_tasks" in current_user.permissions,
            "is_admin": "manage_users" in current_user.permissions,
        },
    }
