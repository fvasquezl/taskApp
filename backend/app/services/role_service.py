"""
Role service layer - business logic for role operations.

This service handles:
    - Role CRUD operations
    - Role-permission management
    - User-role assignments
    - Role validation and constraints
"""

from typing import List, Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import (ResourceConflictException,
                                 ResourceNotFoundException,
                                 ValidationException)
from app.models.permission import Permission
from app.models.role import Role
from app.models.user import User

# Default roles that cannot be deleted
DEFAULT_ROLES = ["Admin", "Manager", "Member"]


def get_all_roles(db: Session) -> List[Role]:
    """
    Get all roles with their permissions.

    Args:
        db: Database session

    Returns:
        List[Role]: List of all roles with permissions eager loaded

    Example:
        >>> roles = get_all_roles(db)
        >>> for role in roles:
        ...     print(f"{role.name}: {len(role.permissions)} permissions")
        Admin: 5 permissions
        Manager: 3 permissions
        Member: 0 permissions
    """
    return db.query(Role).order_by(Role.name).all()


def get_role_by_id(db: Session, role_id: int) -> Optional[Role]:
    """
    Get single role by ID with permissions.

    Args:
        db: Database session
        role_id: Role ID

    Returns:
        Role: Role object with permissions, or None if not found

    Example:
        >>> role = get_role_by_id(db, 1)
        >>> if role:
        ...     print(f"{role.name} has {len(role.permissions)} permissions")
    """
    return db.query(Role).filter(Role.id == role_id).first()


def get_role_by_name(db: Session, name: str) -> Optional[Role]:
    """
    Get role by name.

    Args:
        db: Database session
        name: Role name (case-sensitive)

    Returns:
        Role: Role object with permissions, or None if not found

    Example:
        >>> role = get_role_by_name(db, "Admin")
        >>> if role:
        ...     print(f"Found role: {role.description}")
    """
    return db.query(Role).filter(Role.name == name).first()


def create_role(
    db: Session, name: str, description: str, permission_ids: List[int]
) -> Role:
    """
    Create a new role with permissions.

    Process:
    1. Validate role name uniqueness
    2. Validate all permission IDs exist
    3. Create role
    4. Assign permissions to role
    5. Commit and return

    Args:
        db: Database session
        name: Role name (must be unique)
        description: Role description
        permission_ids: List of permission IDs to assign

    Returns:
        Role: Created role object with permissions

    Raises:
        ResourceConflictException: If role name already exists
        ValidationException: If any permission ID doesn't exist

    Example:
        >>> role = create_role(
        ...     db,
        ...     name="Project Manager",
        ...     description="Manages projects",
        ...     permission_ids=[1, 2, 3]
        ... )
        >>> role.name
        'Project Manager'
        >>> len(role.permissions)
        3

    Security Notes:
        - Role name must be unique
        - Permission IDs are validated
        - Invalid permission IDs raise error
    """
    # Check if role name already exists
    existing_role = get_role_by_name(db, name)
    if existing_role:
        raise ResourceConflictException(
            detail=f"Role '{name}' already exists", field="name"
        )

    # Validate all permission IDs exist
    if permission_ids:
        permissions = (
            db.query(Permission).filter(Permission.id.in_(permission_ids)).all()
        )

        if len(permissions) != len(permission_ids):
            found_ids = {p.id for p in permissions}
            invalid_ids = [pid for pid in permission_ids if pid not in found_ids]
            raise ValidationException(
                detail=f"Invalid permission IDs: {invalid_ids}", field="permission_ids"
            )
    else:
        permissions = []

    # Create role
    role = Role(name=name, description=description)

    # Assign permissions
    role.permissions = permissions

    # Add to database
    db.add(role)
    db.commit()
    db.refresh(role)

    return role


def update_role(
    db: Session,
    role_id: int,
    name: Optional[str] = None,
    description: Optional[str] = None,
    permission_ids: Optional[List[int]] = None,
) -> Role:
    """
    Update role details and/or permissions.

    All parameters are optional (partial update).
    If permission_ids is provided, it replaces all existing permissions.

    Args:
        db: Database session
        role_id: Role ID to update
        name: New role name (optional)
        description: New description (optional)
        permission_ids: New list of permission IDs (optional, replaces all)

    Returns:
        Role: Updated role object

    Raises:
        ResourceNotFoundException: If role doesn't exist
        ResourceConflictException: If new name already exists
        ValidationException: If any permission ID doesn't exist

    Example:
        >>> role = update_role(
        ...     db,
        ...     role_id=2,
        ...     description="Updated description",
        ...     permission_ids=[1, 2]
        ... )
        >>> role.description
        'Updated description'

    Security Notes:
        - Can update default roles (Admin, Manager, Member)
        - Name uniqueness is enforced
        - Permission validation is required
    """
    # Get existing role
    role = get_role_by_id(db, role_id)
    if not role:
        raise ResourceNotFoundException(
            detail=f"Role with ID {role_id} not found",
            resource_type="role",
            resource_id=str(role_id),
        )

    # Update name if provided
    if name is not None and name != role.name:
        # Check if new name already exists
        existing_role = get_role_by_name(db, name)
        if existing_role:
            raise ResourceConflictException(
                detail=f"Role '{name}' already exists", field="name"
            )
        role.name = name

    # Update description if provided
    if description is not None:
        role.description = description

    # Update permissions if provided
    if permission_ids is not None:
        # Validate all permission IDs exist
        if permission_ids:
            permissions = (
                db.query(Permission).filter(Permission.id.in_(permission_ids)).all()
            )

            if len(permissions) != len(permission_ids):
                found_ids = {p.id for p in permissions}
                invalid_ids = [pid for pid in permission_ids if pid not in found_ids]
                raise ValidationException(
                    detail=f"Invalid permission IDs: {invalid_ids}",
                    field="permission_ids",
                )
            role.permissions = permissions
        else:
            # Empty list means remove all permissions
            role.permissions = []

    # Commit changes
    db.commit()
    db.refresh(role)

    return role


def delete_role(db: Session, role_id: int) -> bool:
    """
    Delete a role.

    Prevents deletion if:
    1. Role is a default role (Admin, Manager, Member)
    2. Role has assigned users

    Args:
        db: Database session
        role_id: Role ID to delete

    Returns:
        bool: True if deleted successfully, False if role has users

    Raises:
        ResourceNotFoundException: If role doesn't exist
        ValidationException: If role is a default role

    Example:
        >>> deleted = delete_role(db, role_id=5)
        >>> if deleted:
        ...     print("Role deleted")
        ... else:
        ...     print("Cannot delete: role has users")

    Security Notes:
        - Default roles cannot be deleted
        - Roles with users cannot be deleted (referential integrity)
        - Use CASCADE delete on role_permissions (automatic cleanup)
    """
    # Get role
    role = get_role_by_id(db, role_id)
    if not role:
        raise ResourceNotFoundException(
            detail=f"Role with ID {role_id} not found",
            resource_type="role",
            resource_id=str(role_id),
        )

    # Prevent deletion of default roles
    if role.name in DEFAULT_ROLES:
        raise ValidationException(
            detail=f"Cannot delete default role: {role.name}", field="role_id"
        )

    # Check if role has users
    if role.users:
        # Return False instead of raising error for better UX
        return False

    # Delete role (role_permissions will be deleted via CASCADE)
    db.delete(role)
    db.commit()

    return True


def assign_role_to_user(db: Session, user_id: int, role_id: int) -> bool:
    """
    Assign a role to a user.

    Args:
        db: Database session
        user_id: User ID
        role_id: Role ID

    Returns:
        bool: True if assigned, False if already assigned

    Raises:
        ResourceNotFoundException: If user or role doesn't exist

    Example:
        >>> assigned = assign_role_to_user(db, user_id=1, role_id=2)
        >>> if assigned:
        ...     print("Role assigned")
        ... else:
        ...     print("User already has this role")

    Security Notes:
        - Both user and role must exist
        - Duplicate assignments are prevented
        - User can have multiple roles
    """
    # Get user
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ResourceNotFoundException(
            detail=f"User with ID {user_id} not found",
            resource_type="user",
            resource_id=str(user_id),
        )

    # Get role
    role = get_role_by_id(db, role_id)
    if not role:
        raise ResourceNotFoundException(
            detail=f"Role with ID {role_id} not found",
            resource_type="role",
            resource_id=str(role_id),
        )

    # Check if user already has this role
    if role in user.roles:
        return False

    # Assign role
    user.roles.append(role)
    db.commit()

    return True


def remove_role_from_user(db: Session, user_id: int, role_id: int) -> bool:
    """
    Remove a role from a user.

    Args:
        db: Database session
        user_id: User ID
        role_id: Role ID

    Returns:
        bool: True if removed, False if user didn't have role

    Raises:
        ResourceNotFoundException: If user or role doesn't exist

    Example:
        >>> removed = remove_role_from_user(db, user_id=1, role_id=2)
        >>> if removed:
        ...     print("Role removed")
        ... else:
        ...     print("User didn't have this role")

    Security Notes:
        - Both user and role must exist
        - Removing non-existent assignment returns False (not error)
        - User can have zero roles
    """
    # Get user
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise ResourceNotFoundException(
            detail=f"User with ID {user_id} not found",
            resource_type="user",
            resource_id=str(user_id),
        )

    # Get role
    role = get_role_by_id(db, role_id)
    if not role:
        raise ResourceNotFoundException(
            detail=f"Role with ID {role_id} not found",
            resource_type="role",
            resource_id=str(role_id),
        )

    # Check if user has this role
    if role not in user.roles:
        return False

    # Remove role
    user.roles.remove(role)
    db.commit()

    return True


def get_users_with_role(db: Session, role_id: int) -> List[User]:
    """
    Get all users who have a specific role.

    Args:
        db: Database session
        role_id: Role ID

    Returns:
        List[User]: List of users with this role

    Raises:
        ResourceNotFoundException: If role doesn't exist

    Example:
        >>> users = get_users_with_role(db, role_id=1)
        >>> for user in users:
        ...     print(f"{user.name} has Admin role")

    Usage:
        Useful for checking if a role can be deleted
        or for listing role members.
    """
    # Get role
    role = get_role_by_id(db, role_id)
    if not role:
        raise ResourceNotFoundException(
            detail=f"Role with ID {role_id} not found",
            resource_type="role",
            resource_id=str(role_id),
        )

    return role.users


def count_roles(db: Session) -> int:
    """
    Count total number of roles.

    Args:
        db: Database session

    Returns:
        int: Total number of roles

    Example:
        >>> count = count_roles(db)
        >>> count
        3
    """
    return db.query(Role).count()
