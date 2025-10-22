"""
Authentication tests.

Tests for:
    - User registration
    - User login
    - Token validation
    - /auth/me endpoint
    - Password validation
    - Error handling
"""

import pytest
from fastapi import status

from app.core.security import (create_access_token, validate_password_strength,
                               verify_password, verify_token)
from app.services import user_service


class TestPasswordFunctions:
    """Test password hashing and validation."""

    def test_hash_password(self):
        """Test password hashing."""
        password = "SecurePass123!"
        hashed = verify_password.__globals__["hash_password"](password)

        assert hashed != password
        assert len(hashed) == 60  # Bcrypt hash length
        assert hashed.startswith("$2b$")  # Bcrypt prefix

    def test_verify_password_correct(self):
        """Test password verification with correct password."""
        from app.core.security import hash_password

        password = "SecurePass123!"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Test password verification with incorrect password."""
        from app.core.security import hash_password

        password = "SecurePass123!"
        hashed = hash_password(password)

        assert verify_password("WrongPassword", hashed) is False

    def test_validate_password_strength_valid(self):
        """Test password strength validation with valid password."""
        assert validate_password_strength("SecurePass123!") is True

    def test_validate_password_strength_too_short(self):
        """Test password validation fails for short password."""
        with pytest.raises(ValueError, match="at least 8 characters"):
            validate_password_strength("Short1!")

    def test_validate_password_strength_no_uppercase(self):
        """Test password validation fails without uppercase."""
        with pytest.raises(ValueError, match="uppercase letter"):
            validate_password_strength("securepass123!")

    def test_validate_password_strength_no_lowercase(self):
        """Test password validation fails without lowercase."""
        with pytest.raises(ValueError, match="lowercase letter"):
            validate_password_strength("SECUREPASS123!")

    def test_validate_password_strength_no_digit(self):
        """Test password validation fails without digit."""
        with pytest.raises(ValueError, match="digit"):
            validate_password_strength("SecurePass!")

    def test_validate_password_strength_no_special(self):
        """Test password validation fails without special character."""
        with pytest.raises(ValueError, match="special character"):
            validate_password_strength("SecurePass123")


class TestJWTFunctions:
    """Test JWT token creation and validation."""

    def test_create_access_token(self):
        """Test JWT token creation."""
        token_data = {
            "user_id": 1,
            "email": "test@example.com",
            "name": "Test User",
            "permissions": ["create_tasks"],
        }
        token = create_access_token(token_data)

        assert isinstance(token, str)
        assert len(token) > 100  # JWT tokens are long
        assert "." in token  # JWT format: header.payload.signature

    def test_verify_token_valid(self):
        """Test token verification with valid token."""
        token_data = {
            "user_id": 1,
            "email": "test@example.com",
            "name": "Test User",
            "permissions": ["create_tasks"],
        }
        token = create_access_token(token_data)
        payload = verify_token(token)

        assert payload["sub"] == "1"
        assert payload["email"] == "test@example.com"
        assert payload["name"] == "Test User"
        assert "create_tasks" in payload["permissions"]

    def test_verify_token_invalid(self):
        """Test token verification with invalid token."""
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            verify_token("invalid.token.here")

        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED


class TestUserRegistration:
    """Test user registration endpoint."""

    def test_register_success(self, client):
        """Test successful user registration."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "name": "New User",
                "email": "newuser@example.com",
                "password": "NewPass123!",
            },
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()

        # Check JSON:API format
        assert "data" in data
        assert data["data"]["type"] == "users"
        assert "id" in data["data"]
        assert data["data"]["attributes"]["name"] == "New User"
        assert data["data"]["attributes"]["email"] == "newuser@example.com"
        assert "password" not in data["data"]["attributes"]
        assert "hashed_password" not in data["data"]["attributes"]

    def test_register_duplicate_email(self, client, test_user):
        """Test registration fails with duplicate email."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Another User",
                "email": test_user.email,  # Same email as test_user
                "password": "AnotherPass123!",
            },
        )

        assert response.status_code == status.HTTP_409_CONFLICT
        assert "already registered" in response.json()["detail"].lower()

    def test_register_weak_password(self, client):
        """Test registration fails with weak password."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Weak Password User",
                "email": "weak@example.com",
                "password": "weak",  # Too short, no uppercase, no special char
            },
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_register_invalid_email(self, client):
        """Test registration fails with invalid email."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Invalid Email User",
                "email": "not-an-email",
                "password": "ValidPass123!",
            },
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_register_missing_fields(self, client):
        """Test registration fails with missing fields."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Incomplete User"
                # Missing email and password
            },
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class TestUserLogin:
    """Test user login endpoint."""

    def test_login_success(self, client, test_user):
        """Test successful login."""
        response = client.post(
            "/api/v1/auth/login",
            data={"username": test_user.email, "password": "TestPass123!"},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0
        assert isinstance(data["access_token"], str)
        assert len(data["access_token"]) > 100

    def test_login_invalid_email(self, client):
        """Test login fails with non-existent email."""
        response = client.post(
            "/api/v1/auth/login",
            data={"username": "nonexistent@example.com", "password": "SomePass123!"},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "invalid credentials" in response.json()["detail"].lower()

    def test_login_wrong_password(self, client, test_user):
        """Test login fails with wrong password."""
        response = client.post(
            "/api/v1/auth/login",
            data={"username": test_user.email, "password": "WrongPassword123!"},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "invalid credentials" in response.json()["detail"].lower()

    def test_login_missing_credentials(self, client):
        """Test login fails with missing credentials."""
        response = client.post(
            "/api/v1/auth/login",
            data={
                "username": "test@example.com"
                # Missing password
            },
        )

        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY

    def test_login_token_contains_permissions(self, client, test_manager):
        """Test login token contains user permissions."""
        response = client.post(
            "/api/v1/auth/login",
            data={"username": test_manager.email, "password": "ManagerPass123!"},
        )

        assert response.status_code == status.HTTP_200_OK
        token = response.json()["access_token"]

        # Decode token and check permissions
        payload = verify_token(token)
        assert "permissions" in payload
        assert "create_tasks" in payload["permissions"]
        assert "assign_tasks" in payload["permissions"]


class TestAuthMe:
    """Test /auth/me endpoint."""

    def test_auth_me_success(self, client, auth_headers, test_user):
        """Test /auth/me returns current user info."""
        response = client.get("/api/v1/auth/me", headers=auth_headers)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        # Check JSON:API format
        assert "data" in data
        assert data["data"]["type"] == "users"
        assert data["data"]["id"] == str(test_user.id)
        assert data["data"]["attributes"]["email"] == test_user.email
        assert data["data"]["attributes"]["name"] == test_user.name

        # Check roles included
        assert "roles" in data["data"]["attributes"]
        assert isinstance(data["data"]["attributes"]["roles"], list)

        # Check permissions included
        assert "permissions" in data["data"]["attributes"]
        assert isinstance(data["data"]["attributes"]["permissions"], list)

    def test_auth_me_without_token(self, client):
        """Test /auth/me fails without token."""
        response = client.get("/api/v1/auth/me")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_auth_me_invalid_token(self, client):
        """Test /auth/me fails with invalid token."""
        response = client.get(
            "/api/v1/auth/me", headers={"Authorization": "Bearer invalid.token.here"}
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_auth_me_expired_token(self, client, test_user):
        """Test /auth/me fails with expired token."""
        from datetime import timedelta

        # Create token with negative expiration (already expired)
        token_data = {
            "user_id": test_user.id,
            "email": test_user.email,
            "name": test_user.name,
            "permissions": [],
        }
        expired_token = create_access_token(
            token_data, expires_delta=timedelta(seconds=-1)
        )

        response = client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"}
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_auth_me_manager_has_permissions(self, client, manager_auth_headers):
        """Test /auth/me shows manager permissions."""
        response = client.get("/api/v1/auth/me", headers=manager_auth_headers)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        permissions = data["data"]["attributes"]["permissions"]
        assert "create_tasks" in permissions
        assert "assign_tasks" in permissions
        assert "delete_tasks" in permissions

    def test_auth_me_admin_has_all_permissions(self, client, admin_auth_headers):
        """Test /auth/me shows admin has all permissions."""
        response = client.get("/api/v1/auth/me", headers=admin_auth_headers)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()

        permissions = data["data"]["attributes"]["permissions"]
        assert "create_tasks" in permissions
        assert "assign_tasks" in permissions
        assert "delete_tasks" in permissions
        assert "view_all_tasks" in permissions
        assert "manage_users" in permissions


class TestUserService:
    """Test user service functions."""

    def test_create_user_success(self, db):
        """Test user creation through service."""
        from app.schemas.user import UserRegister

        user_data = UserRegister(
            name="Service User", email="service@example.com", password="ServicePass123!"
        )

        user = user_service.create_user(db, user_data)

        assert user.id is not None
        assert user.email == "service@example.com"
        assert user.name == "Service User"
        assert verify_password("ServicePass123!", user.hashed_password)
        assert len(user.roles) > 0  # Has default Member role

    def test_authenticate_user_success(self, db, test_user):
        """Test user authentication."""
        user = user_service.authenticate_user(db, test_user.email, "TestPass123!")

        assert user is not None
        assert user.id == test_user.id
        assert user.email == test_user.email

    def test_authenticate_user_wrong_password(self, db, test_user):
        """Test authentication fails with wrong password."""
        user = user_service.authenticate_user(db, test_user.email, "WrongPassword")

        assert user is None

    def test_get_user_permissions(self, db, test_manager):
        """Test getting user permissions."""
        permissions = user_service.get_user_permissions(db, test_manager.id)

        assert isinstance(permissions, list)
        assert "create_tasks" in permissions
        assert "assign_tasks" in permissions
        assert "delete_tasks" in permissions

    def test_get_user_by_email(self, db, test_user):
        """Test getting user by email."""
        user = user_service.get_user_by_email(db, test_user.email)

        assert user is not None
        assert user.id == test_user.id
        assert user.email == test_user.email

    def test_get_user_by_id(self, db, test_user):
        """Test getting user by ID."""
        user = user_service.get_user_by_id(db, test_user.id)

        assert user is not None
        assert user.id == test_user.id
        assert user.email == test_user.email
