"""
Authentication endpoints.

Provides:
    - POST /api/v1/auth/register - User registration
    - POST /api/v1/auth/login - User login (returns JWT)
    - GET /api/v1/auth/me - Get current user info
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.config import settings
from app.core.exceptions import (AuthenticationException, ErrorCodes,
                                 ResourceConflictException,
                                 ValidationException, jsonapi_error_response)
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.jsonapi import (JSONAPIRelationship, JSONAPIResource,
                                 JSONAPIResourceIdentifier, JSONAPIResponse)
from app.schemas.user import (RoleInfo, TokenResponse, UserLogin, UserRegister,
                              UserResponse, UserWithRolesResponse)
from app.services import user_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=JSONAPIResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register new user",
    description="Create a new user account with email and password",
)
def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """
    Register a new user.

    Process:
    1. Validate password strength
    2. Check email uniqueness
    3. Hash password
    4. Create user with default "Member" role
    5. Return user data in JSON:API format

    Request Body:
        {
            "name": "John Doe",
            "email": "john@example.com",
            "password": "SecurePass123!"
        }

    Response (201 Created):
        {
            "data": {
                "type": "users",
                "id": "1",
                "attributes": {
                    "name": "John Doe",
                    "email": "john@example.com",
                    "created_at": "2025-10-21T10:00:00Z"
                },
                "links": {
                    "self": "/api/v1/users/1"
                }
            }
        }

    Errors:
        - 400: Password doesn't meet requirements
        - 409: Email already exists
        - 422: Validation error
    """
    try:
        # Create user
        user = user_service.create_user(db, user_data)

        # Convert to UserResponse schema
        user_response = UserResponse.model_validate(user)

        # Build JSON:API resource
        resource = JSONAPIResource(
            type="users",
            id=str(int(user.id)),
            attributes=user_response.model_dump(),
            links={"self": f"/api/v1/users/{int(user.id)}"},
        )

        # Return JSON:API response
        return JSONAPIResponse(data=resource)

    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.detail)
    except ResourceConflictException as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=e.detail)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Login user",
    description="Authenticate user and receive JWT access token",
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
):
    """
    Login user and return JWT access token.

    OAuth2 password flow - uses form data (not JSON).

    Process:
    1. Authenticate user with email (username field) and password
    2. Load user roles and permissions
    3. Create JWT token with user data and permissions
    4. Return token with expiration time

    Request (Form Data):
        username=john@example.com&password=SecurePass123!

    Response (200 OK):
        {
            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "token_type": "bearer",
            "expires_in": 3600
        }

    JWT Token Claims:
        {
            "sub": "1",
            "email": "john@example.com",
            "name": "John Doe",
            "permissions": ["create_tasks", "assign_tasks"],
            "exp": 1698764400,
            "iat": 1698760800,
            "type": "access"
        }

    Errors:
        - 401: Invalid credentials (wrong email or password)

    Security Notes:
        - Uses OAuth2PasswordRequestForm (username field = email)
        - Password verified with constant-time comparison
        - Returns generic error for security (doesn't reveal if email exists)
        - Implement rate limiting on this endpoint (5 req/min recommended)
    """
    # Authenticate user (form_data.username is the email)
    user = user_service.authenticate_user(
        db,
        email=form_data.username,  # OAuth2 uses "username" field
        password=form_data.password,
    )

    if not user:
        # Generic error - don't reveal if email exists
        raise AuthenticationException("Invalid credentials")

    # Get user permissions
    permissions = user_service.get_user_permissions(db, int(user.id))

    # Create access token with user data and permissions
    token_data = {
        "user_id": int(user.id),
        "email": str(user.email),
        "name": str(user.name),
        "permissions": permissions,
    }
    access_token = create_access_token(token_data)

    # Return token response
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,  # Convert to seconds
    )


@router.post(
    "/login-json",
    response_model=TokenResponse,
    summary="Login user (JSON)",
    description="Authenticate user with JSON body and receive JWT access token",
)
def login_json(credentials: UserLogin, db: Session = Depends(get_db)):
    """
    Login user with JSON body and return JWT access token.

    Alternative to /login endpoint that accepts JSON instead of form data.
    More convenient for modern applications and mobile apps.

    Process:
    1. Authenticate user with email and password
    2. Load user roles and permissions
    3. Create JWT token with user data and permissions
    4. Return token with expiration time

    Request (JSON):
        {
            "email": "john@example.com",
            "password": "SecurePass123!"
        }

    Response (200 OK):
        {
            "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
            "token_type": "bearer",
            "expires_in": 3600
        }

    JWT Token Claims:
        {
            "sub": "1",
            "email": "john@example.com",
            "name": "John Doe",
            "permissions": ["create_tasks", "assign_tasks"],
            "exp": 1698764400,
            "iat": 1698760800,
            "type": "access"
        }

    Errors:
        - 401: Invalid credentials (wrong email or password)

    Security Notes:
        - Password verified with constant-time comparison
        - Returns generic error for security (doesn't reveal if email exists)
        - Implement rate limiting on this endpoint (5 req/min recommended)
    """
    # Authenticate user
    user = user_service.authenticate_user(
        db,
        email=credentials.email,
        password=credentials.password,
    )

    if not user:
        # Generic error - don't reveal if email exists
        raise AuthenticationException("Invalid credentials")

    # Get user permissions
    permissions = user_service.get_user_permissions(db, int(user.id))

    # Create access token with user data and permissions
    token_data = {
        "user_id": int(user.id),
        "email": str(user.email),
        "name": str(user.name),
        "permissions": permissions,
    }
    access_token = create_access_token(token_data)

    # Return token response
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,  # Convert to seconds
    )


@router.get(
    "/me",
    response_model=JSONAPIResponse,
    summary="Get current user",
    description="Get authenticated user's information with roles and permissions",
)
def get_current_user_info(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    """
    Get current authenticated user's information.

    Requires authentication (JWT token in Authorization header).

    Process:
    1. Extract and verify JWT token
    2. Load user from database
    3. Load user's roles and permissions
    4. Return user data in JSON:API format

    Request Headers:
        Authorization: Bearer <jwt_token>

    Response (200 OK):
        {
            "data": {
                "type": "users",
                "id": "1",
                "attributes": {
                    "name": "John Doe",
                    "email": "john@example.com",
                    "created_at": "2025-10-21T10:00:00Z",
                    "roles": [
                        {
                            "id": 2,
                            "name": "Manager",
                            "description": "Can create and assign tasks"
                        }
                    ],
                    "permissions": ["create_tasks", "assign_tasks", "delete_tasks"]
                },
                "relationships": {
                    "roles": {
                        "data": [
                            {"type": "roles", "id": "2"}
                        ]
                    }
                },
                "links": {
                    "self": "/api/v1/users/1"
                }
            }
        }

    Errors:
        - 401: Invalid or missing token

    Usage:
        This endpoint is useful for:
        - Frontend to get current user info on load
        - Verify token is still valid
        - Get fresh permission list
        - Display user profile
    """
    # Get user permissions
    permissions = user_service.get_user_permissions(db, int(current_user.id))

    # Build user response with roles and permissions
    user_response = UserWithRolesResponse(
        name=str(current_user.name),
        email=str(current_user.email),
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
        roles=[
            RoleInfo(
                id=int(role.id),
                name=str(role.name),
                description=str(role.description) if role.description else None,
            )
            for role in current_user.roles
        ],
        permissions=permissions,
    )

    # Build JSON:API resource
    resource = JSONAPIResource(
        type="users",
        id=str(int(current_user.id)),
        attributes=user_response.model_dump(),
        relationships={
            "roles": JSONAPIRelationship(
                data=[
                    JSONAPIResourceIdentifier(type="roles", id=str(int(role.id)))
                    for role in current_user.roles
                ]
            )
        },
        links={"self": f"/api/v1/users/{int(current_user.id)}"},
    )

    # Return JSON:API response
    return JSONAPIResponse(data=resource)
