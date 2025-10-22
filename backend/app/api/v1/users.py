"""
User management API endpoints.

Provides admin operations for user management.
All endpoints require authentication and manage_users permission (admin only).
"""

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_permission
from app.core.exceptions import (ResourceConflictException,
                                 ResourceNotFoundException,
                                 ValidationException)
from app.models.user import User
from app.schemas.jsonapi import JSONAPIListResponse, JSONAPIResponse
from app.schemas.user import (UserListResponse, UserRoleUpdate, UserUpdate,
                              UserWithRolesResponse)
from app.services import role_service, user_service

router = APIRouter()


@router.get("/users", response_model=JSONAPIListResponse)
def list_users(
    page_number: int = Query(1, alias="page[number]", ge=1, description="Page number"),
    page_size: int = Query(
        10, alias="page[size]", ge=1, le=100, description="Page size"
    ),
    filter_email: Optional[str] = Query(
        None, alias="filter[email]", description="Filter by email"
    ),
    filter_name: Optional[str] = Query(
        None, alias="filter[name]", description="Filter by name"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    """
    Get list of all users with pagination and filtering.

    **Authentication**: Required
    **Permission**: `manage_users` (admin only)

    **Query Parameters**:
        - page[number]: Page number (default: 1)
        - page[size]: Page size (default: 10, max: 100)
        - filter[email]: Filter by email (partial match)
        - filter[name]: Filter by name (partial match)

    **Response**: JSON:API list of user resources with roles

    **Example**:
    ```bash
    # List all users (page 1, 10 per page)
    curl http://localhost:8000/api/v1/users \\
      -H "Authorization: Bearer <token>"

    # Filter by email
    curl "http://localhost:8000/api/v1/users?filter[email]=john" \\
      -H "Authorization: Bearer <token>"

    # Pagination
    curl "http://localhost:8000/api/v1/users?page[number]=2&page[size]=20" \\
      -H "Authorization: Bearer <token>"
    ```

    **Errors**:
        - 403: Missing manage_users permission
    """
    # Calculate offset
    skip = (page_number - 1) * page_size

    # Build query
    query = db.query(User)

    # Apply filters
    if filter_email:
        query = query.filter(User.email.ilike(f"%{filter_email}%"))
    if filter_name:
        query = query.filter(User.name.ilike(f"%{filter_name}%"))

    # Get total count for pagination
    total = query.count()

    # Get paginated results
    users = query.offset(skip).limit(page_size).all()

    # Build JSON:API response
    data = []
    included = []
    role_ids_seen = set()

    for user in users:
        # Build user resource
        user_data = {
            "type": "users",
            "id": str(int(user.id)),
            "attributes": {
                "name": user.name,
                "email": user.email,
                "created_at": user.created_at.isoformat(),
                "updated_at": user.updated_at.isoformat() if user.updated_at else None,
            },
            "relationships": {
                "roles": {
                    "data": [
                        {"type": "roles", "id": str(int(role.id))} for role in user.roles
                    ]
                }
            },
            "links": {"self": f"/api/v1/users/{int(user.id)}"},
        }
        data.append(user_data)

        # Add roles to included (avoid duplicates)
        for role in user.roles:
            if role.id not in role_ids_seen:
                role_ids_seen.add(role.id)
                included.append(
                    {
                        "type": "roles",
                        "id": str(int(role.id)),
                        "attributes": {
                            "name": role.name,
                            "description": role.description,
                        },
                    }
                )

    # Calculate pagination metadata
    total_pages = (total + page_size - 1) // page_size  # Ceiling division

    # Build pagination links
    base_url = f"/api/v1/users?page[size]={page_size}"
    if filter_email:
        base_url += f"&filter[email]={filter_email}"
    if filter_name:
        base_url += f"&filter[name]={filter_name}"

    links = {
        "self": f"{base_url}&page[number]={page_number}",
        "first": f"{base_url}&page[number]=1",
        "last": f"{base_url}&page[number]={total_pages}",
    }

    if page_number > 1:
        links["prev"] = f"{base_url}&page[number]={page_number - 1}"
    if page_number < total_pages:
        links["next"] = f"{base_url}&page[number]={page_number + 1}"

    return JSONAPIListResponse(
        data=data,
        included=included if included else None,
        meta={
            "total": total,
            "page": {
                "number": page_number,
                "size": page_size,
                "total_pages": total_pages,
            },
        },
        links=links,
    )


@router.get("/users/{user_id}", response_model=JSONAPIResponse)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    """
    Get single user details with roles and permissions.

    **Authentication**: Required
    **Permission**: `manage_users` (admin only)

    **Path Parameters**:
        - user_id: User ID

    **Response**: JSON:API user resource with roles and permissions

    **Example**:
    ```bash
    curl http://localhost:8000/api/v1/users/5 \\
      -H "Authorization: Bearer <token>"
    ```

    **Errors**:
        - 403: Missing manage_users permission
        - 404: User not found
    """
    # Get user
    user = user_service.get_user_by_id(db, user_id)
    if not user:
        raise ResourceNotFoundException(
            detail=f"User with ID {user_id} not found",
            resource_type="user",
            resource_id=str(user_id),
        )

    # Get user permissions
    permissions = user_service.get_user_permissions(db, user_id)

    # Build response
    data = {
        "type": "users",
        "id": str(int(user.id)),
        "attributes": {
            "name": user.name,
            "email": user.email,
            "created_at": user.created_at.isoformat(),
            "updated_at": user.updated_at.isoformat() if user.updated_at else None,
            "permissions": permissions,
        },
        "relationships": {
            "roles": {
                "data": [{"type": "roles", "id": str(int(role.id))} for role in user.roles]
            }
        },
        "links": {"self": f"/api/v1/users/{int(user.id)}"},
    }

    # Build included roles
    included = [
        {
            "type": "roles",
            "id": str(int(role.id)),
            "attributes": {"name": role.name, "description": role.description},
        }
        for role in user.roles
    ]

    return JSONAPIResponse(data=data, included=included if included else None)


@router.patch("/users/{user_id}", response_model=JSONAPIResponse)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    """
    Update user information (name, email).

    **Authentication**: Required
    **Permission**: `manage_users` (admin only)

    **Path Parameters**:
        - user_id: User ID to update

    **Request Body**: UserUpdate schema (all fields optional)
    ```json
    {
        "name": "Jane Doe",
        "email": "jane@example.com"
    }
    ```

    **Response**: 200 OK with updated user resource

    **Example**:
    ```bash
    curl -X PATCH http://localhost:8000/api/v1/users/5 \\
      -H "Authorization: Bearer <token>" \\
      -H "Content-Type: application/json" \\
      -d '{"name": "Jane Doe"}'
    ```

    **Errors**:
        - 400: Validation error
        - 403: Missing manage_users permission
        - 404: User not found
        - 409: New email already exists
    """
    # Update user
    try:
        user = user_service.update_user(
            db,
            user_id=user_id,
            name=user_data.name,
            email=user_data.email,
            password=user_data.password,
        )
    except (ValidationException, ResourceConflictException) as e:
        raise e.to_http_exception()

    if not user:
        raise ResourceNotFoundException(
            detail=f"User with ID {user_id} not found",
            resource_type="user",
            resource_id=str(user_id),
        )

    # Build response
    data = {
        "type": "users",
        "id": str(int(user.id)),
        "attributes": {
            "name": user.name,
            "email": user.email,
            "created_at": user.created_at.isoformat(),
            "updated_at": user.updated_at.isoformat() if user.updated_at else None,
        },
        "relationships": {
            "roles": {
                "data": [{"type": "roles", "id": str(int(role.id))} for role in user.roles]
            }
        },
        "links": {"self": f"/api/v1/users/{int(user.id)}"},
    }

    # Build included roles
    included = [
        {
            "type": "roles",
            "id": str(int(role.id)),
            "attributes": {"name": role.name, "description": role.description},
        }
        for role in user.roles
    ]

    return JSONAPIResponse(data=data, included=included if included else None)


@router.post("/users/{user_id}/roles", response_model=JSONAPIResponse)
def assign_roles_to_user(
    user_id: int,
    role_data: UserRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("manage_users")),
):
    """
    Assign multiple roles to a user (replaces all existing roles).

    **Authentication**: Required
    **Permission**: `manage_users` (admin only)

    **Path Parameters**:
        - user_id: User ID

    **Request Body**:
    ```json
    {
        "role_ids": [1, 2, 3]
    }
    ```

    **Response**: 200 OK with updated user resource

    **Example**:
    ```bash
    curl -X POST http://localhost:8000/api/v1/users/5/roles \\
      -H "Authorization: Bearer <token>" \\
      -H "Content-Type: application/json" \\
      -d '{"role_ids": [1, 2]}'
    ```

    **Errors**:
        - 400: Invalid role IDs
        - 403: Missing manage_users permission
        - 404: User not found

    **Note**: This endpoint REPLACES all existing roles with the provided roles.
    """
    # Get user
    user = user_service.get_user_by_id(db, user_id)
    if not user:
        raise ResourceNotFoundException(
            detail=f"User with ID {user_id} not found",
            resource_type="user",
            resource_id=str(user_id),
        )

    # Validate all role IDs exist
    if role_data.role_ids:
        roles = [role_service.get_role_by_id(db, rid) for rid in role_data.role_ids]
        if any(role is None for role in roles):
            invalid_ids = [
                rid for rid, role in zip(role_data.role_ids, roles) if role is None
            ]
            raise ValidationException(
                detail=f"Invalid role IDs: {invalid_ids}", field="role_ids"
            )
        # Replace all roles
        user.roles = [role for role in roles if role is not None]
    else:
        # Empty list means remove all roles
        user.roles = []

    db.commit()
    db.refresh(user)

    # Get updated permissions
    permissions = user_service.get_user_permissions(db, user_id)

    # Build response
    data = {
        "type": "users",
        "id": str(int(user.id)),
        "attributes": {
            "name": user.name,
            "email": user.email,
            "created_at": user.created_at.isoformat(),
            "updated_at": user.updated_at.isoformat() if user.updated_at else None,
            "permissions": permissions,
        },
        "relationships": {
            "roles": {
                "data": [{"type": "roles", "id": str(int(role.id))} for role in user.roles]
            }
        },
        "links": {"self": f"/api/v1/users/{int(user.id)}"},
    }

    # Build included roles
    included = [
        {
            "type": "roles",
            "id": str(int(role.id)),
            "attributes": {"name": role.name, "description": role.description},
        }
        for role in user.roles
    ]

    return JSONAPIResponse(data=data, included=included if included else None)
