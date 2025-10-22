"""
Authorization tests for Sprint 3.

Tests role management, user management, and permission enforcement.
Comprehensive coverage of:
    - Role service layer
    - Role endpoints
    - User management endpoints
    - Permission enforcement
    - Authorization examples
"""

import pytest
from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import (ResourceConflictException,
                                 ResourceNotFoundException,
                                 ValidationException)
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User
from app.services import permission_service, role_service

# ============================================================================
# Role Service Tests
# ============================================================================


class TestRoleService:
    """Test role service business logic."""

    def test_get_all_roles(self, db: Session):
        """Test getting all roles."""
        roles = role_service.get_all_roles(db)
        assert len(roles) == 3  # Admin, Manager, Member
        role_names = {role.name for role in roles}
        assert "Admin" in role_names
        assert "Manager" in role_names
        assert "Member" in role_names

    def test_get_role_by_id(self, db: Session):
        """Test getting role by ID."""
        # Get Admin role (typically ID 1)
        admin_role = role_service.get_role_by_name(db, "Admin")
        assert admin_role is not None

        role = role_service.get_role_by_id(db, admin_role.id)
        assert role is not None
        assert role.name == "Admin"
        assert len(role.permissions) > 0

    def test_get_role_by_id_not_found(self, db: Session):
        """Test getting non-existent role."""
        role = role_service.get_role_by_id(db, 9999)
        assert role is None

    def test_get_role_by_name(self, db: Session):
        """Test getting role by name."""
        role = role_service.get_role_by_name(db, "Manager")
        assert role is not None
        assert role.name == "Manager"

    def test_get_role_by_name_not_found(self, db: Session):
        """Test getting non-existent role by name."""
        role = role_service.get_role_by_name(db, "NonexistentRole")
        assert role is None

    def test_create_role_success(self, db: Session):
        """Test creating a new role."""
        # Get some permission IDs
        perms = permission_service.get_all_permissions(db)
        perm_ids = [p.id for p in perms[:2]]

        role = role_service.create_role(
            db,
            name="Test Role",
            description="Test description",
            permission_ids=perm_ids,
        )

        assert role.id is not None
        assert role.name == "Test Role"
        assert role.description == "Test description"
        assert len(role.permissions) == 2

    def test_create_role_duplicate_name(self, db: Session):
        """Test creating role with duplicate name."""
        with pytest.raises(ResourceConflictException):
            role_service.create_role(
                db,
                name="Admin",  # Already exists
                description="Duplicate",
                permission_ids=[],
            )

    def test_create_role_invalid_permission_ids(self, db: Session):
        """Test creating role with invalid permission IDs."""
        with pytest.raises(ValidationException):
            role_service.create_role(
                db,
                name="Invalid Role",
                description="Has invalid permissions",
                permission_ids=[9999, 10000],  # Don't exist
            )

    def test_update_role_success(self, db: Session):
        """Test updating role."""
        # Create a role first
        role = role_service.create_role(
            db, name="Update Test", description="Original", permission_ids=[]
        )

        # Update it
        updated = role_service.update_role(
            db, role_id=role.id, description="Updated description"
        )

        assert updated.description == "Updated description"
        assert updated.name == "Update Test"  # Unchanged

    def test_update_role_not_found(self, db: Session):
        """Test updating non-existent role."""
        with pytest.raises(ResourceNotFoundException):
            role_service.update_role(db, role_id=9999, description="Updated")

    def test_delete_role_success(self, db: Session):
        """Test deleting role."""
        # Create a role
        role = role_service.create_role(
            db, name="Delete Test", description="Will be deleted", permission_ids=[]
        )

        # Delete it
        deleted = role_service.delete_role(db, role.id)
        assert deleted is True

        # Verify it's gone
        role = role_service.get_role_by_id(db, role.id)
        assert role is None

    def test_delete_default_role(self, db: Session):
        """Test deleting default role (should fail)."""
        admin_role = role_service.get_role_by_name(db, "Admin")
        with pytest.raises(ValidationException):
            role_service.delete_role(db, admin_role.id)

    def test_delete_role_with_users(self, db: Session, test_user: User):
        """Test deleting role that has users (should return False)."""
        # test_user has Member role
        member_role = role_service.get_role_by_name(db, "Member")
        deleted = role_service.delete_role(db, member_role.id)
        assert deleted is False

    def test_assign_role_to_user(self, db: Session, test_user: User):
        """Test assigning role to user."""
        manager_role = role_service.get_role_by_name(db, "Manager")

        assigned = role_service.assign_role_to_user(
            db, user_id=test_user.id, role_id=manager_role.id
        )

        assert assigned is True
        db.refresh(test_user)
        role_names = {role.name for role in test_user.roles}
        assert "Manager" in role_names

    def test_assign_role_duplicate(self, db: Session, test_user: User):
        """Test assigning role user already has."""
        member_role = role_service.get_role_by_name(db, "Member")

        # User already has Member role
        assigned = role_service.assign_role_to_user(
            db, user_id=test_user.id, role_id=member_role.id
        )

        assert assigned is False

    def test_remove_role_from_user(self, db: Session, test_manager: User):
        """Test removing role from user."""
        manager_role = role_service.get_role_by_name(db, "Manager")

        removed = role_service.remove_role_from_user(
            db, user_id=test_manager.id, role_id=manager_role.id
        )

        assert removed is True
        db.refresh(test_manager)
        role_names = {role.name for role in test_manager.roles}
        assert "Manager" not in role_names


# ============================================================================
# Permission Service Tests
# ============================================================================


class TestPermissionService:
    """Test permission service."""

    def test_get_all_permissions(self, db: Session):
        """Test getting all permissions."""
        perms = permission_service.get_all_permissions(db)
        assert len(perms) == 5  # As per seed data
        perm_names = {p.name for p in perms}
        assert "create_tasks" in perm_names
        assert "assign_tasks" in perm_names
        assert "delete_tasks" in perm_names
        assert "view_all_tasks" in perm_names
        assert "manage_users" in perm_names

    def test_get_permission_by_name(self, db: Session):
        """Test getting permission by name."""
        perm = permission_service.get_permission_by_name(db, "create_tasks")
        assert perm is not None
        assert perm.name == "create_tasks"

    def test_check_permission_exists(self, db: Session):
        """Test checking if permission exists."""
        assert permission_service.check_permission_exists(db, "create_tasks") is True
        assert permission_service.check_permission_exists(db, "nonexistent") is False


# ============================================================================
# Role Endpoints Tests
# ============================================================================


class TestRoleEndpoints:
    """Test role management API endpoints."""

    def test_list_roles(self, client, db: Session):
        """Test GET /roles - list all roles."""
        response = client.get("/api/v1/roles")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "data" in data
        assert len(data["data"]) == 3  # Admin, Manager, Member

    def test_get_role_by_id(self, client, db: Session):
        """Test GET /roles/{id} - get single role."""
        admin_role = role_service.get_role_by_name(db, "Admin")
        response = client.get(f"/api/v1/roles/{admin_role.id}")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert data["data"]["attributes"]["name"] == "Admin"
        assert "permissions" in data["data"]["relationships"]

    def test_get_role_not_found(self, client):
        """Test GET /roles/{id} with invalid ID."""
        response = client.get("/api/v1/roles/9999")
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_create_role_as_admin(self, client, admin_auth_headers, db: Session):
        """Test POST /roles - create role as admin."""
        perms = permission_service.get_all_permissions(db)
        perm_ids = [p.id for p in perms[:2]]

        response = client.post(
            "/api/v1/roles",
            headers=admin_auth_headers,
            json={
                "name": "Project Lead",
                "description": "Leads projects",
                "permission_ids": perm_ids,
            },
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["data"]["attributes"]["name"] == "Project Lead"

    def test_create_role_without_permission(self, client, auth_headers):
        """Test POST /roles - create role without permission (403)."""
        response = client.post(
            "/api/v1/roles",
            headers=auth_headers,
            json={"name": "Test Role", "description": "Test", "permission_ids": []},
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_create_role_unauthenticated(self, client):
        """Test POST /roles without authentication (401)."""
        response = client.post(
            "/api/v1/roles",
            json={"name": "Test Role", "description": "Test", "permission_ids": []},
        )

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_update_role_as_admin(self, client, admin_auth_headers, db: Session):
        """Test PATCH /roles/{id} - update role as admin."""
        # Create a role first
        role = role_service.create_role(
            db, name="Update Test API", description="Original", permission_ids=[]
        )

        response = client.patch(
            f"/api/v1/roles/{role.id}",
            headers=admin_auth_headers,
            json={"description": "Updated via API"},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["data"]["attributes"]["description"] == "Updated via API"

    def test_delete_role_as_admin(self, client, admin_auth_headers, db: Session):
        """Test DELETE /roles/{id} - delete role as admin."""
        # Create a role first
        role = role_service.create_role(
            db, name="Delete Test API", description="Will be deleted", permission_ids=[]
        )

        response = client.delete(f"/api/v1/roles/{role.id}", headers=admin_auth_headers)

        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_delete_default_role(self, client, admin_auth_headers, db: Session):
        """Test DELETE /roles/{id} - cannot delete default role."""
        admin_role = role_service.get_role_by_name(db, "Admin")
        response = client.delete(
            f"/api/v1/roles/{admin_role.id}", headers=admin_auth_headers
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_assign_role_to_user_endpoint(
        self, client, admin_auth_headers, db: Session, test_user: User
    ):
        """Test POST /roles/{role_id}/users/{user_id} - assign role."""
        manager_role = role_service.get_role_by_name(db, "Manager")

        response = client.post(
            f"/api/v1/roles/{manager_role.id}/users/{test_user.id}",
            headers=admin_auth_headers,
        )

        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_remove_role_from_user_endpoint(
        self, client, admin_auth_headers, db: Session, test_manager: User
    ):
        """Test DELETE /roles/{role_id}/users/{user_id} - remove role."""
        manager_role = role_service.get_role_by_name(db, "Manager")

        response = client.delete(
            f"/api/v1/roles/{manager_role.id}/users/{test_manager.id}",
            headers=admin_auth_headers,
        )

        assert response.status_code == status.HTTP_204_NO_CONTENT

    def test_list_permissions(self, client):
        """Test GET /permissions - list all permissions."""
        response = client.get("/api/v1/permissions")
        assert response.status_code == status.HTTP_200_OK

        data = response.json()
        assert "data" in data
        assert data["meta"]["total"] == 5


# ============================================================================
# User Management Endpoints Tests
# ============================================================================


class TestUserEndpoints:
    """Test user management API endpoints."""

    def test_list_users_as_admin(self, client, admin_auth_headers, db: Session):
        """Test GET /users - list users as admin."""
        response = client.get("/api/v1/users", headers=admin_auth_headers)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "data" in data
        assert len(data["data"]) >= 3  # At least 3 test users
        assert "meta" in data
        assert "page" in data["meta"]

    def test_list_users_with_pagination(self, client, admin_auth_headers):
        """Test GET /users with pagination."""
        response = client.get(
            "/api/v1/users?page[number]=1&page[size]=2", headers=admin_auth_headers
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data["data"]) <= 2
        assert data["meta"]["page"]["size"] == 2

    def test_list_users_without_permission(self, client, auth_headers):
        """Test GET /users without permission (403)."""
        response = client.get("/api/v1/users", headers=auth_headers)

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_get_user_by_id_as_admin(self, client, admin_auth_headers, test_user: User):
        """Test GET /users/{id} - get user as admin."""
        response = client.get(
            f"/api/v1/users/{test_user.id}", headers=admin_auth_headers
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["data"]["attributes"]["email"] == test_user.email
        assert "permissions" in data["data"]["attributes"]

    def test_get_user_not_found(self, client, admin_auth_headers):
        """Test GET /users/{id} with invalid ID."""
        response = client.get("/api/v1/users/9999", headers=admin_auth_headers)

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_update_user_as_admin(self, client, admin_auth_headers, test_user: User):
        """Test PATCH /users/{id} - update user as admin."""
        response = client.patch(
            f"/api/v1/users/{test_user.id}",
            headers=admin_auth_headers,
            json={"name": "Updated Name"},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["data"]["attributes"]["name"] == "Updated Name"

    def test_assign_roles_to_user(
        self, client, admin_auth_headers, db: Session, test_user: User
    ):
        """Test POST /users/{id}/roles - assign roles to user."""
        manager_role = role_service.get_role_by_name(db, "Manager")

        response = client.post(
            f"/api/v1/users/{test_user.id}/roles",
            headers=admin_auth_headers,
            json={"role_ids": [manager_role.id]},
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        # Check if permissions updated
        assert len(data["data"]["attributes"]["permissions"]) > 0


# ============================================================================
# Authorization Examples Tests
# ============================================================================


class TestAuthorizationExamples:
    """Test authorization example endpoints."""

    def test_public_endpoint(self, client):
        """Test public endpoint (no auth required)."""
        response = client.get("/api/v1/examples/public")
        assert response.status_code == status.HTTP_200_OK
        assert "public" in response.json()["access_level"]

    def test_authenticated_endpoint(self, client, auth_headers):
        """Test authenticated endpoint (any user)."""
        response = client.get("/api/v1/examples/authenticated", headers=auth_headers)

        assert response.status_code == status.HTTP_200_OK
        assert "authenticated" in response.json()["access_level"]

    def test_authenticated_endpoint_without_token(self, client):
        """Test authenticated endpoint without token (401)."""
        response = client.get("/api/v1/examples/authenticated")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_create_tasks_permission_endpoint(self, client, manager_auth_headers):
        """Test endpoint requiring create_tasks permission."""
        response = client.get(
            "/api/v1/examples/create-tasks-only", headers=manager_auth_headers
        )

        assert response.status_code == status.HTTP_200_OK
        assert "create_tasks" in response.json()["access_level"]

    def test_create_tasks_without_permission(self, client, auth_headers):
        """Test create_tasks endpoint without permission (403)."""
        response = client.get(
            "/api/v1/examples/create-tasks-only", headers=auth_headers
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_only_endpoint(self, client, admin_auth_headers):
        """Test admin-only endpoint."""
        response = client.get("/api/v1/examples/admin-only", headers=admin_auth_headers)

        assert response.status_code == status.HTTP_200_OK
        assert "admin" in response.json()["access_level"]

    def test_admin_only_without_permission(self, client, manager_auth_headers):
        """Test admin endpoint without manage_users permission (403)."""
        response = client.get(
            "/api/v1/examples/admin-only", headers=manager_auth_headers
        )

        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_manager_or_admin_endpoint(self, client, manager_auth_headers):
        """Test endpoint requiring any of multiple permissions."""
        response = client.get(
            "/api/v1/examples/manager-or-admin", headers=manager_auth_headers
        )

        assert response.status_code == status.HTTP_200_OK

    def test_my_permissions_endpoint(self, client, manager_auth_headers):
        """Test endpoint to view own permissions."""
        response = client.get(
            "/api/v1/examples/my-permissions", headers=manager_auth_headers
        )

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "permissions" in data["user"]
        assert "permission_details" in data
        assert data["permission_details"]["can_create_tasks"] is True


# ============================================================================
# Permission Enforcement Tests
# ============================================================================


class TestPermissionEnforcement:
    """Test permission checking and enforcement."""

    def test_require_permission_decorator(
        self, client, manager_auth_headers, auth_headers
    ):
        """Test require_permission dependency."""
        # Manager has create_tasks permission
        response = client.get(
            "/api/v1/examples/create-tasks-only", headers=manager_auth_headers
        )
        assert response.status_code == status.HTTP_200_OK

        # Member doesn't have create_tasks permission
        response = client.get(
            "/api/v1/examples/create-tasks-only", headers=auth_headers
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_require_any_permission_decorator(
        self, client, manager_auth_headers, admin_auth_headers, auth_headers
    ):
        """Test require_any_permission dependency."""
        # Manager has create_tasks
        response = client.get(
            "/api/v1/examples/manager-or-admin", headers=manager_auth_headers
        )
        assert response.status_code == status.HTTP_200_OK

        # Admin has manage_users
        response = client.get(
            "/api/v1/examples/manager-or-admin", headers=admin_auth_headers
        )
        assert response.status_code == status.HTTP_200_OK

        # Member has neither
        response = client.get("/api/v1/examples/manager-or-admin", headers=auth_headers)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_admin_operations_require_manage_users(
        self, client, manager_auth_headers, admin_auth_headers
    ):
        """Test that admin operations require manage_users permission."""
        # Manager cannot create roles
        response = client.post(
            "/api/v1/roles",
            headers=manager_auth_headers,
            json={"name": "Test", "description": "Test", "permission_ids": []},
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

        # Admin can create roles
        response = client.post(
            "/api/v1/roles",
            headers=admin_auth_headers,
            json={
                "name": "Test Role From Test",
                "description": "Test",
                "permission_ids": [],
            },
        )
        assert response.status_code == status.HTTP_201_CREATED
