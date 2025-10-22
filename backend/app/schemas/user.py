"""
User-related Pydantic schemas.

Provides validation and serialization for user data.
All response schemas follow JSON:API format.
"""

import re
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field, validator


class UserRegister(BaseModel):
    """
    Schema for user registration.

    Used for POST /api/v1/auth/register endpoint.

    Attributes:
        name: User's full name (3-100 characters)
        email: Valid email address (unique)
        password: Password meeting strength requirements

    Password Requirements:
        - Minimum 8 characters
        - At least one uppercase letter
        - At least one lowercase letter
        - At least one digit
        - At least one special character

    Example:
        {
            "name": "John Doe",
            "email": "john@example.com",
            "password": "SecurePass123!"
        }
    """

    name: str = Field(..., min_length=3, max_length=100, description="User's full name")
    email: EmailStr = Field(..., description="Valid email address")
    password: str = Field(
        ...,
        min_length=8,
        max_length=100,
        description="Password (min 8 chars, uppercase, lowercase, digit, special char)",
    )

    @validator("name")
    def validate_name(cls, v):
        """Validate name contains only letters, spaces, hyphens, and apostrophes."""
        if not re.match(r"^[a-zA-Z\s\-']+$", v):
            raise ValueError(
                "Name must contain only letters, spaces, hyphens, and apostrophes"
            )
        return v.strip()

    @validator("email")
    def validate_email_lowercase(cls, v):
        """Convert email to lowercase for consistency."""
        return v.lower()

    class Config:
        json_schema_extra = {
            "example": {
                "name": "John Doe",
                "email": "john@example.com",
                "password": "SecurePass123!",
            }
        }


class UserLogin(BaseModel):
    """
    Schema for user login.

    Used for POST /api/v1/auth/login endpoint.
    Note: OAuth2PasswordRequestForm expects 'username' field, but we'll accept email.

    Attributes:
        email: User's email address
        password: User's password

    Example:
        {
            "email": "john@example.com",
            "password": "SecurePass123!"
        }
    """

    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., description="User's password")

    @validator("email")
    def validate_email_lowercase(cls, v):
        """Convert email to lowercase for consistency."""
        return v.lower()

    class Config:
        json_schema_extra = {
            "example": {"email": "john@example.com", "password": "SecurePass123!"}
        }


class UserResponse(BaseModel):
    """
    Schema for user response data (attributes only).

    Used in JSON:API resource objects.
    Excludes sensitive data like hashed_password.

    Attributes:
        name: User's full name
        email: User's email address
        created_at: Timestamp when user was created
        updated_at: Timestamp when user was last updated

    Example:
        {
            "name": "John Doe",
            "email": "john@example.com",
            "created_at": "2025-10-21T10:00:00Z",
            "updated_at": "2025-10-21T10:00:00Z"
        }
    """

    name: str
    email: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True  # Enable ORM mode for SQLAlchemy models
        json_schema_extra = {
            "example": {
                "name": "John Doe",
                "email": "john@example.com",
                "created_at": "2025-10-21T10:00:00Z",
                "updated_at": "2025-10-21T10:00:00Z",
            }
        }


class UserInDB(UserResponse):
    """
    Schema for user data including hashed password.

    Internal use only - never expose to API responses.
    Used for database queries and internal operations.

    Attributes:
        id: User's database ID
        hashed_password: Bcrypt hashed password
        (inherits: name, email, created_at, updated_at)

    Security Note:
        Never include hashed_password in API responses!
        This schema is for internal use only.
    """

    id: int
    hashed_password: str

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    """
    Schema for authentication token response.

    Returned after successful login.
    Follows OAuth2 token response format.

    Attributes:
        access_token: JWT access token
        token_type: Token type (always "bearer")
        expires_in: Token expiration time in seconds

    Example:
        {
            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "token_type": "bearer",
            "expires_in": 3600
        }
    """

    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Token expiration time in seconds")

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxIiwiZW1haWwiOiJqb2huQGV4YW1wbGUuY29tIn0.xxx",
                "token_type": "bearer",
                "expires_in": 3600,
            }
        }


class RoleInfo(BaseModel):
    """
    Schema for role information in user responses.

    Used when including role data in user responses.

    Attributes:
        id: Role ID
        name: Role name
        description: Role description
    """

    id: int
    name: str
    description: Optional[str] = None

    class Config:
        from_attributes = True


class UserWithRolesResponse(UserResponse):
    """
    Extended user response including roles.

    Used for /auth/me endpoint to include role information.

    Attributes:
        roles: List of user's roles
        permissions: List of user's permissions (flattened from roles)
        (inherits: name, email, created_at, updated_at)

    Example:
        {
            "name": "John Doe",
            "email": "john@example.com",
            "created_at": "2025-10-21T10:00:00Z",
            "roles": [
                {"id": 2, "name": "Manager", "description": "Can create and assign tasks"}
            ],
            "permissions": ["create_tasks", "assign_tasks", "delete_tasks"]
        }
    """

    roles: List[RoleInfo] = []
    permissions: List[str] = []

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "name": "John Doe",
                "email": "john@example.com",
                "created_at": "2025-10-21T10:00:00Z",
                "updated_at": "2025-10-21T10:00:00Z",
                "roles": [
                    {
                        "id": 2,
                        "name": "Manager",
                        "description": "Can create and assign tasks",
                    }
                ],
                "permissions": ["create_tasks", "assign_tasks", "delete_tasks"],
            }
        }


class UserUpdate(BaseModel):
    """
    Schema for updating user information.

    All fields are optional (partial update).

    Attributes:
        name: New name (optional)
        email: New email (optional)
        password: New password (optional)

    Example:
        {
            "name": "Jane Doe"
        }
    """

    name: Optional[str] = Field(None, min_length=3, max_length=100)
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=8, max_length=100)

    @validator("name")
    def validate_name(cls, v):
        """Validate name contains only letters, spaces, hyphens, and apostrophes."""
        if v is not None and not re.match(r"^[a-zA-Z\s\-']+$", v):
            raise ValueError(
                "Name must contain only letters, spaces, hyphens, and apostrophes"
            )
        return v.strip() if v else v

    @validator("email")
    def validate_email_lowercase(cls, v):
        """Convert email to lowercase for consistency."""
        return v.lower() if v else v

    class Config:
        json_schema_extra = {
            "example": {"name": "Jane Doe", "email": "jane@example.com"}
        }


class UserListResponse(BaseModel):
    """
    Schema for user list response (for pagination).

    Contains user data along with pagination metadata.

    Attributes:
        id: User ID
        name: User's full name
        email: User's email address
        created_at: Timestamp when user was created
        roles: List of user's roles

    Example:
        {
            "id": 1,
            "name": "John Doe",
            "email": "john@example.com",
            "created_at": "2025-10-21T10:00:00Z",
            "roles": [
                {"id": 2, "name": "Manager", "description": "Can create and assign tasks"}
            ]
        }
    """

    id: int
    name: str
    email: str
    created_at: datetime
    roles: List[RoleInfo] = []

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": 1,
                "name": "John Doe",
                "email": "john@example.com",
                "created_at": "2025-10-21T10:00:00Z",
                "roles": [
                    {
                        "id": 2,
                        "name": "Manager",
                        "description": "Can create and assign tasks",
                    }
                ],
            }
        }


class UserRoleUpdate(BaseModel):
    """
    Schema for updating user's roles.

    Replaces all existing roles with the provided roles.

    Attributes:
        role_ids: List of role IDs to assign to user

    Example:
        {
            "role_ids": [1, 2]
        }
    """

    role_ids: List[int] = Field(
        ..., description="List of role IDs to assign to user (replaces all existing)"
    )

    class Config:
        json_schema_extra = {"example": {"role_ids": [1, 2]}}


class UserStatusUpdate(BaseModel):
    """
    Schema for updating user's account status.

    Future enhancement for account activation/deactivation.

    Attributes:
        is_active: Account status (true = active, false = inactive)

    Example:
        {
            "is_active": true
        }
    """

    is_active: bool = Field(..., description="Account status")

    class Config:
        json_schema_extra = {"example": {"is_active": True}}
