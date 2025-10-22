"""
User service layer - business logic for user operations.

This service handles:
    - User creation and registration
    - User authentication
    - Permission retrieval
    - User queries
"""

from typing import List, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceConflictException, ValidationException
from app.core.security import (hash_password, validate_password_strength,
                               verify_password)
from app.models.role import Role
from app.models.user import User
from app.schemas.user import UserRegister


def create_user(db: Session, user_data: UserRegister) -> User:
    """
    Create a new user with hashed password and default role.

    Process:
    1. Validate password strength
    2. Check email uniqueness
    3. Hash password
    4. Create user in database
    5. Assign default "Member" role
    6. Commit and return user

    Args:
        db: Database session
        user_data: User registration data (name, email, password)

    Returns:
        User: Created user object with roles loaded

    Raises:
        ValidationException: If password is weak
        ResourceConflictException: If email already exists

    Example:
        >>> from app.schemas.user import UserRegister
        >>> user_data = UserRegister(
        ...     name="John Doe",
        ...     email="john@example.com",
        ...     password="SecurePass123!"
        ... )
        >>> user = create_user(db, user_data)
        >>> user.email
        'john@example.com'
        >>> len(user.roles)
        1
        >>> user.roles[0].name
        'Member'

    Security Notes:
        - Password is validated before hashing
        - Password is hashed with bcrypt (cost factor 12)
        - Plain password is never stored
        - Email is checked for uniqueness
        - New users get "Member" role by default
    """
    # Validate password strength
    try:
        validate_password_strength(user_data.password)
    except ValueError as e:
        raise ValidationException(detail=str(e), field="password")

    # Check if email already exists
    existing_user = get_user_by_email(db, user_data.email)
    if existing_user:
        raise ResourceConflictException(
            detail=f"Email '{user_data.email}' is already registered", field="email"
        )

    # Hash password
    hashed_password = hash_password(user_data.password)

    # Create user
    user = User(
        name=user_data.name, email=user_data.email, hashed_password=hashed_password
    )

    # Add user to session
    db.add(user)
    db.flush()  # Flush to get user.id before assigning role

    # Assign default "Member" role
    default_role = db.query(Role).filter(Role.name == "Member").first()
    if default_role:
        user.roles.append(default_role)
    else:
        # If Member role doesn't exist, log warning but don't fail
        # This can happen if seed data hasn't been run
        print("WARNING: Default 'Member' role not found. User created without role.")

    # Commit transaction
    db.commit()
    db.refresh(user)

    return user


def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    """
    Authenticate user with email and password.

    Process:
    1. Find user by email
    2. Verify password
    3. Return user if valid, None otherwise

    Args:
        db: Database session
        email: User's email address
        password: Plain text password

    Returns:
        User: Authenticated user object with roles loaded
        None: If authentication fails

    Example:
        >>> user = authenticate_user(db, "john@example.com", "SecurePass123!")
        >>> if user:
        ...     print(f"Welcome {user.name}")
        ... else:
        ...     print("Invalid credentials")

    Security Notes:
        - Uses constant-time password comparison (bcrypt)
        - Returns None for both "user not found" and "wrong password"
          This prevents username enumeration attacks
        - Never log passwords
        - Caller should implement rate limiting on login endpoint
    """
    # Find user by email
    user = get_user_by_email(db, email)
    if not user:
        # Return None instead of raising exception
        # This prevents revealing whether email exists
        return None

    # Verify password
    if not verify_password(password, user.hashed_password):
        # Return None for invalid password
        return None

    # Authentication successful
    return user


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """
    Get user by email address.

    Args:
        db: Database session
        email: Email address to search for

    Returns:
        User: User object if found, None otherwise

    Example:
        >>> user = get_user_by_email(db, "john@example.com")
        >>> if user:
        ...     print(f"Found user: {user.name}")
    """
    return db.query(User).filter(User.email == email.lower()).first()


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    """
    Get user by ID.

    Args:
        db: Database session
        user_id: User ID

    Returns:
        User: User object if found, None otherwise

    Example:
        >>> user = get_user_by_id(db, 1)
        >>> if user:
        ...     print(f"User: {user.name}")
    """
    return db.query(User).filter(User.id == user_id).first()


def get_user_permissions(db: Session, user_id: int) -> List[str]:
    """
    Get all permissions for a user through their roles.

    This function performs a join query to get all unique permissions
    that the user has through their assigned roles.

    Query Logic:
        SELECT DISTINCT p.name
        FROM permissions p
        JOIN role_permissions rp ON p.id = rp.permission_id
        JOIN user_roles ur ON rp.role_id = ur.role_id
        WHERE ur.user_id = :user_id

    Args:
        db: Database session
        user_id: User ID

    Returns:
        list: List of permission names (strings)

    Example:
        >>> permissions = get_user_permissions(db, 1)
        >>> permissions
        ['create_tasks', 'assign_tasks', 'delete_tasks']
        >>> 'create_tasks' in permissions
        True

    Usage in JWT:
        This function is used during login to get all user permissions
        that will be embedded in the JWT token.

        >>> user = authenticate_user(db, email, password)
        >>> permissions = get_user_permissions(db, user.id)
        >>> token = create_access_token({
        ...     "user_id": user.id,
        ...     "email": user.email,
        ...     "name": user.name,
        ...     "permissions": permissions
        ... })

    Performance:
        - Uses indexed joins (user_roles, role_permissions)
        - Returns distinct permissions (no duplicates)
        - Efficient even with multiple roles per user
    """
    query = text(
        """
        SELECT DISTINCT p.name
        FROM permissions p
        JOIN role_permissions rp ON p.id = rp.permission_id
        JOIN user_roles ur ON rp.role_id = ur.role_id
        WHERE ur.user_id = :user_id
        ORDER BY p.name
    """
    )

    result = db.execute(query, {"user_id": user_id})
    permissions = [row[0] for row in result]

    return permissions


def get_users_list(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
    """
    Get list of users with pagination.

    Args:
        db: Database session
        skip: Number of records to skip (offset)
        limit: Maximum number of records to return

    Returns:
        list: List of User objects

    Example:
        >>> users = get_users_list(db, skip=0, limit=10)
        >>> len(users)
        10
        >>> users[0].name
        'John Doe'

    Note:
        For production, consider adding:
        - Sorting options
        - Filtering by role
        - Search by name/email
        - Include/exclude inactive users
    """
    return db.query(User).offset(skip).limit(limit).all()


def count_users(db: Session) -> int:
    """
    Count total number of users.

    Args:
        db: Database session

    Returns:
        int: Total number of users

    Example:
        >>> count = count_users(db)
        >>> count
        42
    """
    return db.query(User).count()


def update_user(
    db: Session,
    user_id: int,
    name: Optional[str] = None,
    email: Optional[str] = None,
    password: Optional[str] = None,
) -> Optional[User]:
    """
    Update user information.

    Args:
        db: Database session
        user_id: User ID to update
        name: New name (optional)
        email: New email (optional)
        password: New password (optional)

    Returns:
        User: Updated user object
        None: If user not found

    Raises:
        ValidationException: If password is weak
        ResourceConflictException: If new email already exists

    Example:
        >>> user = update_user(db, user_id=1, name="Jane Doe")
        >>> user.name
        'Jane Doe'

    Security Notes:
        - Password is validated before hashing
        - Email uniqueness is checked
        - Only provided fields are updated
    """
    user = get_user_by_id(db, user_id)
    if not user:
        return None

    # Update name if provided
    if name is not None:
        user.name = name

    # Update email if provided
    if email is not None:
        # Check if new email already exists (excluding current user)
        existing_user = (
            db.query(User)
            .filter(User.email == email.lower(), User.id != user_id)
            .first()
        )
        if existing_user:
            raise ResourceConflictException(
                detail=f"Email '{email}' is already in use", field="email"
            )
        user.email = email.lower()

    # Update password if provided
    if password is not None:
        # Validate password strength
        try:
            validate_password_strength(password)
        except ValueError as e:
            raise ValidationException(detail=str(e), field="password")

        user.hashed_password = hash_password(password)

    # Commit changes
    db.commit()
    db.refresh(user)

    return user
