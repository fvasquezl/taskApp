"""
Role-related Pydantic schemas.

Provides validation and serialization for role and permission data.
All response schemas follow JSON:API format.
"""

import re
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, validator

# ============================================================================
# Permission Schemas
# ============================================================================


class PermissionResponse(BaseModel):
    """
    Schema for permission response data.

    Used in JSON:API resource objects for permissions.

    Attributes:
        id: Permission ID
        name: Permission name (e.g., "create_tasks")
        description: Permission description

    Example:
        {
            "id": 1,
            "name": "create_tasks",
            "description": "Create new tasks"
        }
    """

    id: int
    name: str
    description: Optional[str] = None

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "name": "create_tasks",
                "description": "Create new tasks",
            }
        }


# ============================================================================
# Role Schemas
# ============================================================================


class RoleBase(BaseModel):
    """
    Base schema for role data.

    Contains common fields shared across role schemas.

    Attributes:
        name: Role name (3-50 characters, alphanumeric with spaces/hyphens)
        description: Role description (optional)
    """

    name: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="Role name (alphanumeric with spaces and hyphens)",
    )
    description: Optional[str] = Field(
        None, max_length=255, description="Role description"
    )

    @validator("name")
    def validate_name(cls, v):
        """Validate role name format."""
        # Allow letters, numbers, spaces, hyphens
        if not re.match(r"^[a-zA-Z0-9\s\-]+$", v):
            raise ValueError(
                "Role name must contain only letters, numbers, spaces, and hyphens"
            )
        return v.strip()


class RoleCreate(RoleBase):
    """
    Schema for creating a new role.

    Used for POST /api/v1/roles endpoint.

    Attributes:
        name: Role name (must be unique)
        description: Role description
        permission_ids: List of permission IDs to assign to role

    Example:
        {
            "name": "Project Manager",
            "description": "Manages projects and teams",
            "permission_ids": [1, 2, 3]
        }
    """

    permission_ids: List[int] = Field(
        default=[], description="List of permission IDs to assign to role"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "name": "Project Manager",
                "description": "Manages projects and teams",
                "permission_ids": [1, 2, 3],
            }
        }


class RoleUpdate(BaseModel):
    """
    Schema for updating a role.

    All fields are optional (partial update).
    If permission_ids is provided, it replaces all existing permissions.

    Attributes:
        name: New role name (optional)
        description: New description (optional)
        permission_ids: New list of permission IDs (optional, replaces all)

    Example:
        {
            "description": "Updated description",
            "permission_ids": [1, 2]
        }
    """

    name: Optional[str] = Field(
        None, min_length=3, max_length=50, description="New role name"
    )
    description: Optional[str] = Field(
        None, max_length=255, description="New role description"
    )
    permission_ids: Optional[List[int]] = Field(
        None, description="New list of permission IDs (replaces all existing)"
    )

    @validator("name")
    def validate_name(cls, v):
        """Validate role name format."""
        if v is not None:
            if not re.match(r"^[a-zA-Z0-9\s\-]+$", v):
                raise ValueError(
                    "Role name must contain only letters, numbers, spaces, and hyphens"
                )
            return v.strip()
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "description": "Updated description",
                "permission_ids": [1, 2, 3],
            }
        }


class RoleResponse(BaseModel):
    """
    Schema for role response data (attributes only).

    Used in JSON:API resource objects.

    Attributes:
        id: Role ID
        name: Role name
        description: Role description
        created_at: Timestamp when role was created

    Example:
        {
            "id": 2,
            "name": "Manager",
            "description": "Can create and assign tasks",
            "created_at": "2025-10-21T10:00:00Z"
        }
    """

    id: int
    name: str
    description: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 2,
                "name": "Manager",
                "description": "Can create and assign tasks",
                "created_at": "2025-10-21T10:00:00Z",
            }
        }


class RoleWithPermissions(RoleResponse):
    """
    Extended role response including permissions.

    Used when permission details should be included in response.

    Attributes:
        permissions: List of permissions assigned to role
        (inherits: id, name, description, created_at)

    Example:
        {
            "id": 2,
            "name": "Manager",
            "description": "Can create and assign tasks",
            "created_at": "2025-10-21T10:00:00Z",
            "permissions": [
                {
                    "id": 1,
                    "name": "create_tasks",
                    "description": "Create new tasks"
                },
                {
                    "id": 2,
                    "name": "assign_tasks",
                    "description": "Assign tasks to users"
                }
            ]
        }
    """

    permissions: List[PermissionResponse] = []

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 2,
                "name": "Manager",
                "description": "Can create and assign tasks",
                "created_at": "2025-10-21T10:00:00Z",
                "permissions": [
                    {
                        "id": 1,
                        "name": "create_tasks",
                        "description": "Create new tasks",
                    },
                    {
                        "id": 2,
                        "name": "assign_tasks",
                        "description": "Assign tasks to users",
                    },
                ],
            }
        }


# ============================================================================
# Role Assignment Schemas
# ============================================================================


class RoleAssignment(BaseModel):
    """
    Schema for assigning role to user.

    Used for role-user relationship operations.

    Attributes:
        user_id: User ID
        role_id: Role ID

    Example:
        {
            "user_id": 5,
            "role_id": 2
        }
    """

    user_id: int = Field(..., description="User ID", gt=0)
    role_id: int = Field(..., description="Role ID", gt=0)

    class Config:
        json_schema_extra = {"example": {"user_id": 5, "role_id": 2}}


class BulkRoleAssignment(BaseModel):
    """
    Schema for assigning multiple roles to user.

    Used for POST /api/v1/users/{user_id}/roles endpoint.

    Attributes:
        role_ids: List of role IDs to assign

    Example:
        {
            "role_ids": [1, 2, 3]
        }
    """

    role_ids: List[int] = Field(..., description="List of role IDs to assign to user")

    class Config:
        json_schema_extra = {"example": {"role_ids": [1, 2, 3]}}
