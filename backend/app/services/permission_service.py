"""
Permission service layer - business logic for permission operations.

This service handles:
    - Permission queries
    - Permission lookup by name
    - Permission listing
"""

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.permission import Permission


def get_all_permissions(db: Session) -> List[Permission]:
    """
    Get all available permissions.

    Args:
        db: Database session

    Returns:
        List[Permission]: List of all permissions, ordered by name

    Example:
        >>> permissions = get_all_permissions(db)
        >>> for perm in permissions:
        ...     print(f"{perm.name}: {perm.description}")
        assign_tasks: Assign tasks to users
        create_tasks: Create new tasks
        delete_tasks: Delete tasks
        manage_users: Manage users and roles
        view_all_tasks: View all tasks (admin)

    Usage:
        - Display available permissions in role creation forms
        - Show permissions in admin panels
        - Document API authorization requirements
    """
    return db.query(Permission).order_by(Permission.name).all()


def get_permission_by_id(db: Session, permission_id: int) -> Optional[Permission]:
    """
    Get permission by ID.

    Args:
        db: Database session
        permission_id: Permission ID

    Returns:
        Permission: Permission object, or None if not found

    Example:
        >>> perm = get_permission_by_id(db, 1)
        >>> if perm:
        ...     print(f"Permission: {perm.name}")
    """
    return db.query(Permission).filter(Permission.id == permission_id).first()


def get_permission_by_name(db: Session, name: str) -> Optional[Permission]:
    """
    Get permission by name.

    Args:
        db: Database session
        name: Permission name (e.g., "create_tasks")

    Returns:
        Permission: Permission object, or None if not found

    Example:
        >>> perm = get_permission_by_name(db, "create_tasks")
        >>> if perm:
        ...     print(f"Description: {perm.description}")
        Description: Create new tasks

    Usage:
        - Validate permission names in code
        - Look up permission details
        - Check permission existence
    """
    return db.query(Permission).filter(Permission.name == name).first()


def get_permissions_by_ids(db: Session, permission_ids: List[int]) -> List[Permission]:
    """
    Get multiple permissions by IDs.

    Args:
        db: Database session
        permission_ids: List of permission IDs

    Returns:
        List[Permission]: List of permissions (may be fewer if some IDs invalid)

    Example:
        >>> perms = get_permissions_by_ids(db, [1, 2, 3])
        >>> for perm in perms:
        ...     print(perm.name)
        create_tasks
        assign_tasks
        delete_tasks

    Usage:
        - Validate permission IDs in role creation
        - Bulk load permissions
    """
    return db.query(Permission).filter(Permission.id.in_(permission_ids)).all()


def count_permissions(db: Session) -> int:
    """
    Count total number of permissions.

    Args:
        db: Database session

    Returns:
        int: Total number of permissions

    Example:
        >>> count = count_permissions(db)
        >>> count
        5
    """
    return db.query(Permission).count()


def check_permission_exists(db: Session, name: str) -> bool:
    """
    Check if a permission exists by name.

    Args:
        db: Database session
        name: Permission name

    Returns:
        bool: True if permission exists, False otherwise

    Example:
        >>> exists = check_permission_exists(db, "create_tasks")
        >>> exists
        True
        >>> exists = check_permission_exists(db, "nonexistent_perm")
        >>> exists
        False

    Usage:
        - Validate permission names before using in code
        - Check permission availability
    """
    return db.query(Permission).filter(Permission.name == name).first() is not None
