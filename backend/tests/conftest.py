"""
Pytest configuration and fixtures for testing.

Provides:
    - Test database setup/teardown
    - Test client for API requests
    - Test user fixtures
"""

from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.database import Base, get_db
from app.main import app
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User

# Use in-memory SQLite for tests
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

# Create test engine with single connection
engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db() -> Generator:
    """
    Create test database session.

    Creates tables before each test and drops them after.
    This ensures each test has a clean database state.
    """
    # Create all tables
    Base.metadata.create_all(bind=engine)

    # Create session
    session = TestingSessionLocal()

    # Seed default roles and permissions
    _seed_test_data(session)

    try:
        yield session
    finally:
        session.close()
        # Drop all tables
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db) -> Generator:
    """
    Create test client with test database.

    Overrides the get_db dependency to use test database.
    """

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def _seed_test_data(session):
    """
    Seed test database with default roles and permissions.

    Creates:
        - 3 roles: Admin, Manager, Member
        - 5 permissions: create_tasks, assign_tasks, delete_tasks, view_all_tasks, manage_users
        - Role-permission mappings
    """
    # Create permissions
    permissions = [
        Permission(name="create_tasks", description="Create new tasks"),
        Permission(name="assign_tasks", description="Assign tasks to users"),
        Permission(name="delete_tasks", description="Delete tasks"),
        Permission(name="view_all_tasks", description="View all tasks in the system"),
        Permission(name="manage_users", description="Manage user accounts and roles"),
    ]
    session.add_all(permissions)
    session.flush()

    # Create roles
    admin_role = Role(name="Admin", description="Full system access")
    manager_role = Role(name="Manager", description="Can create and assign tasks")
    member_role = Role(
        name="Member", description="Can view and complete assigned tasks"
    )

    # Assign permissions to roles
    admin_role.permissions = permissions  # Admin gets all permissions
    manager_role.permissions = permissions[:3]  # Manager gets create, assign, delete
    # Member gets no default permissions

    session.add_all([admin_role, manager_role, member_role])
    session.commit()


@pytest.fixture
def test_user(db) -> User:
    """
    Create a test user with Member role.

    Returns:
        User: Test user object
    """
    user = User(
        name="Test User",
        email="test@example.com",
        hashed_password=hash_password("TestPass123!"),
    )
    db.add(user)
    db.flush()

    # Assign Member role
    member_role = db.query(Role).filter(Role.name == "Member").first()
    if member_role:
        user.roles.append(member_role)

    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def test_manager(db) -> User:
    """
    Create a test user with Manager role.

    Returns:
        User: Test manager object
    """
    user = User(
        name="Test Manager",
        email="manager@example.com",
        hashed_password=hash_password("ManagerPass123!"),
    )
    db.add(user)
    db.flush()

    # Assign Manager role
    manager_role = db.query(Role).filter(Role.name == "Manager").first()
    if manager_role:
        user.roles.append(manager_role)

    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def test_admin(db) -> User:
    """
    Create a test user with Admin role.

    Returns:
        User: Test admin object
    """
    user = User(
        name="Test Admin",
        email="admin@example.com",
        hashed_password=hash_password("AdminPass123!"),
    )
    db.add(user)
    db.flush()

    # Assign Admin role
    admin_role = db.query(Role).filter(Role.name == "Admin").first()
    if admin_role:
        user.roles.append(admin_role)

    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def auth_headers(client, test_user) -> dict:
    """
    Get authentication headers for test user.

    Returns:
        dict: Headers with Bearer token
    """
    response = client.post(
        "/api/v1/auth/login",
        data={"username": test_user.email, "password": "TestPass123!"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def manager_auth_headers(client, test_manager) -> dict:
    """
    Get authentication headers for test manager.

    Returns:
        dict: Headers with Bearer token
    """
    response = client.post(
        "/api/v1/auth/login",
        data={"username": test_manager.email, "password": "ManagerPass123!"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_auth_headers(client, test_admin) -> dict:
    """
    Get authentication headers for test admin.

    Returns:
        dict: Headers with Bearer token
    """
    response = client.post(
        "/api/v1/auth/login",
        data={"username": test_admin.email, "password": "AdminPass123!"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
