"""
Role management API endpoints.

Provides CRUD operations for roles and role-permission management.
All endpoints require authentication and manage_users permission (admin only).
"""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permission
from app.core.exceptions import (ResourceConflictException,
                                 ResourceNotFoundException,
                                 ValidationException)
from app.models.user import User
from app.schemas.jsonapi import JSONAPIListResponse, JSONAPIResponse
from app.schemas.role import (PermissionResponse, RoleCreate, RoleUpdate,
                              RoleWithPermissions)
from app.services import permission_service, role_service

router = APIRouter()


@router.get("/roles", response_model=JSONAPIListResponse)
def list_roles(db: Session = Depends(get_db)):
    """
    Get list of all roles with their permissions.

    **Authentication**: Optional (can be public or require login based on choice)
    **Permission**: None (public information)

    **Response**: JSON:API list of role resources with included permissions

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/roles
    ```

    **Note**: Currently public. For restricted access, add:
    `current_user: User = Depends(get_current_user)`
    """
    # Get all roles with permissions
    roles = role_service.get_all_roles(db)

    # Convert to response format
    data = []
    included = []
    permission_ids_seen = set()

    for role in roles:
        # Build role resource
        role_data = {
            "type": "roles",
            "id": str(int(role.id)),
            "attributes": {
                "name": role.name,
                "description": role.description,
                "created_at": role.created_at.isoformat(),
            },
            "relationships": {
                "permissions": {
                    "data": [
                        {"type": "permissions", "id": str(int(perm.id))}
                        for perm in role.permissions
                    ]
                }
            },
            "links": {"self": f"/api/v1/roles/{int(role.id)}"},
        }
        data.append(role_data)

        # Add permissions to included (avoid duplicates)
        for perm in role.permissions:
            if perm.id not in permission_ids_seen:
                permission_ids_seen.add(perm.id)
                included.append(
                    {
                        "type": "permissions",
                        "id": str(int(perm.id)),
                        "attributes": {
                            "name": perm.name,
                            "description": perm.description,
                        },
                    }
                )

    return JSONAPIListResponse(
        data=data,
        included=included if included else None,
        meta={"total": len(roles)},
        links={"self": "/api/v1/roles"},
    )


@router.get("/roles/{role_id}", response_model=JSONAPIResponse)
def get_role(role_id: int, db: Session = Depends(get_db)):
    """
    Get a single role by ID with its permissions.

    **Authentication**: Optional
    **Permission**: None (public information)

    **Path Parameters**:
        - role_id: Role ID

    **Response**: JSON:API single role resource with included permissions

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/roles/1
    ```

    **Errors**:
        - 404: Role not found
    """
    # Get role
    role = role_service.get_role_by_id(db, role_id)
    if not role:
        raise ResourceNotFoundException(
            detail=f"Role with ID {role_id} not found",
            resource_type="role",
            resource_id=str(role_id),
        )

    # Build response
    data = {
        "type": "roles",
        "id": str(int(role.id)),
        "attributes": {
            "name": role.name,
            "description": role.description,
            "created_at": role.created_at.isoformat(),
        },
        "relationships": {
            "permissions": {
                "data": [
                    {"type": "permissions", "id": str(int(perm.id))}
                    for perm in role.permissions
                ]
            }
        },
        "links": {"self": f"/api/v1/roles/{int(role.id)}"},
    }

    # Build included permissions
    included = [
        {
            "type": "permissions",
            "id": str(int(perm.id)),
            "attributes": {"name": perm.name, "description": perm.description},
        }
        for perm in role.permissions
    ]

    return JSONAPIResponse(data=data, included=included if included else None)


@router.post(
    "/roles", response_model=JSONAPIResponse, status_code=status.HTTP_201_CREATED
)
def create_role(
    role_data: RoleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    """
    Create a new role with permissions.

    **Authentication**: Required
    **Permission**: `manage_users` (admin only)

    **Request Body**: RoleCreate schema
    ```json
    {
        "name": "Project Manager",
        "description": "Manages projects",
        "permission_ids": [1, 2, 3]
    }
    ```

    **Response**: 201 Created with role resource

    **Example**:
    ```bash
    curl -X POST http://localhost:8000/api/v1/roles \\
      -H "Authorization: Bearer <token>" \\
      -H "Content-Type: application/json" \\
      -d '{
        "name": "Project Manager",
        "description": "Manages projects",
        "permission_ids": [1, 2, 3]
      }'
    ```

    **Errors**:
        - 400: Validation error (invalid permission IDs)
        - 403: Missing manage_users permission
        - 409: Role name already exists
    """
    # Create role
    try:
        role = role_service.create_role(
            db,
            name=role_data.name,
            description=role_data.description,
            permission_ids=role_data.permission_ids,
        )
    except (ResourceConflictException, ValidationException) as e:
        raise e.to_http_exception()

    # Build response
    data = {
        "type": "roles",
        "id": str(int(role.id)),
        "attributes": {
            "name": role.name,
            "description": role.description,
            "created_at": role.created_at.isoformat(),
        },
        "relationships": {
            "permissions": {
                "data": [
                    {"type": "permissions", "id": str(int(perm.id))}
                    for perm in role.permissions
                ]
            }
        },
        "links": {"self": f"/api/v1/roles/{int(role.id)}"},
    }

    # Build included permissions
    included = [
        {
            "type": "permissions",
            "id": str(int(perm.id)),
            "attributes": {"name": perm.name, "description": perm.description},
        }
        for perm in role.permissions
    ]

    return JSONAPIResponse(data=data, included=included if included else None)


@router.patch("/roles/{role_id}", response_model=JSONAPIResponse)
def update_role(
    role_id: int,
    role_data: RoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    """
    Update a role (name, description, and/or permissions).

    **Authentication**: Required
    **Permission**: `manage_users` (admin only)

    **Path Parameters**:
        - role_id: Role ID to update

    **Request Body**: RoleUpdate schema (all fields optional)
    ```json
    {
        "description": "Updated description",
        "permission_ids": [1, 2]
    }
    ```

    **Response**: 200 OK with updated role resource

    **Example**:
    ```bash
    curl -X PATCH http://localhost:8000/api/v1/roles/2 \\
      -H "Authorization: Bearer <token>" \\
      -H "Content-Type: application/json" \\
      -d '{"description": "Updated description"}'
    ```

    **Errors**:
        - 400: Validation error
        - 403: Missing manage_users permission
        - 404: Role not found
        - 409: New name already exists
    """
    # Update role
    try:
        role = role_service.update_role(
            db,
            role_id=role_id,
            name=role_data.name,
            description=role_data.description,
            permission_ids=role_data.permission_ids,
        )
    except (
        ResourceNotFoundException,
        ResourceConflictException,
        ValidationException,
    ) as e:
        raise e.to_http_exception()

    # Build response
    data = {
        "type": "roles",
        "id": str(int(role.id)),
        "attributes": {
            "name": role.name,
            "description": role.description,
            "created_at": role.created_at.isoformat(),
        },
        "relationships": {
            "permissions": {
                "data": [
                    {"type": "permissions", "id": str(int(perm.id))}
                    for perm in role.permissions
                ]
            }
        },
        "links": {"self": f"/api/v1/roles/{int(role.id)}"},
    }

    # Build included permissions
    included = [
        {
            "type": "permissions",
            "id": str(int(perm.id)),
            "attributes": {"name": perm.name, "description": perm.description},
        }
        for perm in role.permissions
    ]

    return JSONAPIResponse(data=data, included=included if included else None)


@router.delete("/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_role(
    role_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    """
    Delete a role.

    **Authentication**: Required
    **Permission**: `manage_users` (admin only)

    **Path Parameters**:
        - role_id: Role ID to delete

    **Response**: 204 No Content (success)

    **Example**:
    ```bash
    curl -X DELETE http://localhost:8000/api/v1/roles/5 \\
      -H "Authorization: Bearer <token>"
    ```

    **Errors**:
        - 400: Cannot delete role (default role or has users)
        - 403: Missing manage_users permission
        - 404: Role not found

    **Business Rules**:
        - Default roles (Admin, Manager, Member) cannot be deleted
        - Roles with assigned users cannot be deleted
    """
    try:
        deleted = role_service.delete_role(db, role_id)
    except (ResourceNotFoundException, ValidationException) as e:
        raise e.to_http_exception()

    if not deleted:
        # Role has users assigned
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "errors": [
                    {
                        "status": "400",
                        "code": "ROLE_IN_USE",
                        "title": "Cannot Delete Role",
                        "detail": "Role has users assigned. Remove users from role before deleting.",
                    }
                ]
            },
        )

    # Return 204 No Content (FastAPI automatically handles this)
    return None


@router.post("/roles/{role_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def assign_role_to_user(
    role_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    """
    Assign a role to a user.

    **Authentication**: Required
    **Permission**: `manage_users` (admin only)

    **Path Parameters**:
        - role_id: Role ID to assign
        - user_id: User ID

    **Response**: 204 No Content (success)

    **Example**:
    ```bash
    curl -X POST http://localhost:8000/api/v1/roles/2/users/5 \\
      -H "Authorization: Bearer <token>"
    ```

    **Errors**:
        - 400: User already has this role
        - 403: Missing manage_users permission
        - 404: Role or user not found
    """
    try:
        assigned = role_service.assign_role_to_user(db, user_id, role_id)
    except ResourceNotFoundException as e:
        raise e.to_http_exception()

    if not assigned:
        # User already has this role
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "errors": [
                    {
                        "status": "400",
                        "code": "ROLE_ALREADY_ASSIGNED",
                        "title": "Role Already Assigned",
                        "detail": f"User {user_id} already has role {role_id}",
                    }
                ]
            },
        )

    return None


@router.delete(
    "/roles/{role_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT
)
def remove_role_from_user(
    role_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    """
    Remove a role from a user.

    **Authentication**: Required
    **Permission**: `manage_users` (admin only)

    **Path Parameters**:
        - role_id: Role ID to remove
        - user_id: User ID

    **Response**: 204 No Content (success)

    **Example**:
    ```bash
    curl -X DELETE http://localhost:8000/api/v1/roles/2/users/5 \\
      -H "Authorization: Bearer <token>"
    ```

    **Errors**:
        - 403: Missing manage_users permission
        - 404: Role or user not found, or user doesn't have role
    """
    try:
        removed = role_service.remove_role_from_user(db, user_id, role_id)
    except ResourceNotFoundException as e:
        raise e.to_http_exception()

    if not removed:
        # User didn't have this role
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "errors": [
                    {
                        "status": "404",
                        "code": "ROLE_NOT_ASSIGNED",
                        "title": "Role Not Assigned",
                        "detail": f"User {user_id} does not have role {role_id}",
                    }
                ]
            },
        )

    return None


@router.get("/permissions", response_model=JSONAPIListResponse)
def list_permissions(db: Session = Depends(get_db)):
    """
    Get list of all available permissions.

    **Authentication**: Optional
    **Permission**: None (public information)

    **Response**: JSON:API list of permission resources

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/permissions
    ```

    **Use Cases**:
        - Display available permissions in role creation forms
        - Document API authorization requirements
        - Admin panels
    """
    # Get all permissions
    permissions = permission_service.get_all_permissions(db)

    # Convert to JSON:API format
    data = [
        {
            "type": "permissions",
            "id": str(int(perm.id)),
            "attributes": {"name": perm.name, "description": perm.description},
        }
        for perm in permissions
    ]

    return JSONAPIListResponse(
        data=data,
        meta={"total": len(permissions)},
        links={"self": "/api/v1/permissions"},
    )
