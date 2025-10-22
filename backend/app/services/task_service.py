"""
Task service layer - Business logic for task management.

This is the MOST IMPORTANT module in Sprint 4.
Implements all business rules for task visibility, creation, assignment, and modification.
"""

from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import (AuthorizationException,
                                 ResourceConflictException,
                                 ResourceNotFoundException,
                                 ValidationException)
from app.core.utils import apply_sorting, generate_slug, paginate_query
from app.models.task import Task, TaskStatus
from app.models.user import User

# ============================================================================
# CRITICAL FUNCTION: Task Visibility Filter
# ============================================================================


def get_user_tasks(
    db: Session,
    user: User,
    filters: Dict[str, Any] = None,
    sort: str = "-created_at",
    page_number: int = 1,
    page_size: int = 20,
) -> Tuple[List[Task], Dict[str, Any]]:
    """
    Get tasks visible to user with filtering, sorting, and pagination.

    THIS IS THE MOST IMPORTANT FUNCTION - implements core business rules.

    Business Rules:
        1. Users with "create_tasks" permission can see:
           - Tasks they created (created_by = user.id)
           OR
           - Tasks assigned to them (assigned_to = user.id)

        2. Users without "create_tasks" permission can see:
           - ONLY tasks assigned to them (assigned_to = user.id)

        3. Users with "view_all_tasks" permission (admin):
           - See ALL tasks in the system

    Args:
        db: Database session
        user: Current user (with permissions attached)
        filters: Filter dictionary (status, created_by, assigned_to, search)
        sort: Sort string (e.g., "-created_at", "title")
        page_number: Page number (1-indexed)
        page_size: Items per page

    Returns:
        Tuple[List[Task], Dict]: (tasks, pagination_metadata)

    Security Notes:
        - Visibility rules are CRITICAL - test thoroughly
        - Filters are applied AFTER visibility rules
        - Never expose tasks user shouldn't see
        - Permissions from JWT token (user.permissions)

    Examples:
        # Manager (has create_tasks)
        >>> tasks, meta = get_user_tasks(db, manager_user)
        # Returns tasks created by manager + tasks assigned to manager

        # Member (no create_tasks)
        >>> tasks, meta = get_user_tasks(db, member_user)
        # Returns ONLY tasks assigned to member

        # Admin (has view_all_tasks)
        >>> tasks, meta = get_user_tasks(db, admin_user)
        # Returns ALL tasks
    """
    if filters is None:
        filters = {}

    # Start with base query
    query = db.query(Task).options(joinedload(Task.creator), joinedload(Task.assignee))

    # ========================================================================
    # STEP 1: Apply visibility rules (CRITICAL)
    # ========================================================================

    user_permissions = getattr(user, "permissions", [])

    if "view_all_tasks" in user_permissions:
        # Admin: see everything
        pass  # No filter needed

    elif "create_tasks" in user_permissions:
        # Manager: see tasks they created OR tasks assigned to them
        query = query.filter(
            or_(Task.created_by == user.id, Task.assigned_to == user.id)
        )

    else:
        # Member: see ONLY tasks assigned to them
        query = query.filter(Task.assigned_to == user.id)

    # ========================================================================
    # STEP 2: Apply user filters (on top of visibility rules)
    # ========================================================================

    # Filter by status
    if filters.get("status"):
        query = query.filter(Task.status == filters["status"])

    # Filter by creator
    if filters.get("created_by"):
        query = query.filter(Task.created_by == filters["created_by"])

    # Filter by assignee
    if filters.get("assigned_to"):
        assigned_to_filter = filters["assigned_to"]

        if assigned_to_filter == "me":
            # Tasks assigned to current user
            query = query.filter(Task.assigned_to == user.id)

        elif assigned_to_filter == "none":
            # Unassigned tasks
            query = query.filter(Task.assigned_to.is_(None))

        else:
            # Specific user ID
            try:
                assignee_id = int(assigned_to_filter)
                query = query.filter(Task.assigned_to == assignee_id)
            except (ValueError, TypeError):
                # Invalid ID, skip filter
                pass

    # Filter by search (title or description)
    if filters.get("search"):
        search_term = f"%{filters['search']}%"
        query = query.filter(
            or_(Task.title.ilike(search_term), Task.description.ilike(search_term))
        )

    # ========================================================================
    # STEP 3: Apply sorting
    # ========================================================================

    query = apply_sorting(query, sort, Task)

    # ========================================================================
    # STEP 4: Apply pagination
    # ========================================================================

    tasks, pagination_meta = paginate_query(query, page_number, page_size)

    return tasks, pagination_meta


# ============================================================================
# Task Creation
# ============================================================================


def create_task(
    db: Session,
    user: User,
    title: str,
    description: Optional[str] = None,
    assigned_to_id: Optional[int] = None,
) -> Task:
    """
    Create a new task.

    Prerequisites:
        - User must have "create_tasks" permission (checked in endpoint)

    Business Logic:
        1. Generate unique slug from title
        2. Set creator to current user (created_by)
        3. Optionally assign to another user (assigned_to)
        4. Default status: "todo"

    Args:
        db: Database session
        user: Current user (creator)
        title: Task title
        description: Task description (optional)
        assigned_to_id: User ID to assign task to (optional)

    Returns:
        Task: Created task

    Raises:
        ValidationException: If assigned_to user doesn't exist
        ResourceConflictException: If slug generation fails (unlikely)

    Security:
        - Creator is always current user (from JWT)
        - Cannot set created_by to another user
        - Assigned user must exist in database

    Examples:
        >>> task = create_task(db, user, "Fix bug", assigned_to_id=5)
        >>> task.created_by == user.id
        True
        >>> task.slug
        'fix-bug'
    """
    # Validate assigned_to user exists
    if assigned_to_id is not None:
        assignee = db.query(User).filter(User.id == assigned_to_id).first()
        if not assignee:
            raise ValidationException(
                f"User with ID {assigned_to_id} not found",
                source={"pointer": "/data/attributes/assigned_to_id"},
            )

    # Generate unique slug
    slug = generate_slug(title, db)

    # Create task
    task = Task(
        title=title,
        slug=slug,
        description=description,
        status=TaskStatus.TODO,
        created_by=user.id,
        assigned_to=assigned_to_id,
    )

    db.add(task)
    db.commit()
    db.refresh(task)

    # Eager load relationships
    task = (
        db.query(Task)
        .options(joinedload(Task.creator), joinedload(Task.assignee))
        .filter(Task.id == task.id)
        .first()
    )

    return task


# ============================================================================
# Task Retrieval
# ============================================================================


def get_task_by_id(db: Session, user: User, task_id: int) -> Optional[Task]:
    """
    Get task by ID with visibility check.

    Business Rules:
        - User must be able to see this task (visibility rules apply)
        - If user can't see task, return None (404)

    Args:
        db: Database session
        user: Current user
        task_id: Task ID

    Returns:
        Task or None: Task if user can see it, None otherwise

    Security:
        - CRITICAL: Apply visibility rules
        - Never expose tasks user shouldn't see
        - Return None (404) instead of 403 to avoid information leakage

    Examples:
        # Creator can see their task
        >>> task = get_task_by_id(db, creator_user, task_id)
        >>> task is not None
        True

        # Unrelated user cannot see task
        >>> task = get_task_by_id(db, other_user, task_id)
        >>> task is None
        True
    """
    # Get task with relationships
    task = (
        db.query(Task)
        .options(joinedload(Task.creator), joinedload(Task.assignee))
        .filter(Task.id == task_id)
        .first()
    )

    if not task:
        return None

    # Check if user can see this task
    user_permissions = getattr(user, "permissions", [])

    if "view_all_tasks" in user_permissions:
        # Admin: can see all tasks
        return task

    elif "create_tasks" in user_permissions:
        # Manager: can see if they created it or it's assigned to them
        if task.created_by == user.id or task.assigned_to == user.id:
            return task
        else:
            return None

    else:
        # Member: can see only if assigned to them
        if task.assigned_to == user.id:
            return task
        else:
            return None


# ============================================================================
# Task Update
# ============================================================================


def update_task(
    db: Session,
    user: User,
    task_id: int,
    title: Optional[str] = None,
    description: Optional[str] = None,
    status: Optional[TaskStatus] = None,
) -> Task:
    """
    Update a task.

    Business Rules:
        - Only creator can update their task
        - If title changes, regenerate slug

    Args:
        db: Database session
        user: Current user
        task_id: Task ID
        title: New title (optional)
        description: New description (optional)
        status: New status (optional)

    Returns:
        Task: Updated task

    Raises:
        ResourceNotFoundException: If task not found or not visible
        AuthorizationException: If user is not the creator

    Security:
        - CRITICAL: Only creator can update
        - Verify user.id == task.created_by
        - Don't allow updating created_by or assigned_to (use assign_task)

    Examples:
        >>> task = update_task(db, creator_user, task_id, status="in_progress")
        >>> task.status
        <TaskStatus.IN_PROGRESS: 'in_progress'>
    """
    # Get task
    task = get_task_by_id(db, user, task_id)
    if not task:
        raise ResourceNotFoundException("Task", task_id)

    # Verify user is creator
    if task.created_by != user.id:
        raise AuthorizationException("Only task creator can update the task")

    # Update fields
    if title is not None:
        task.title = title
        # Regenerate slug if title changed
        task.slug = generate_slug(title, db, task_id=task.id)

    if description is not None:
        task.description = description

    if status is not None:
        task.status = status

    db.commit()
    db.refresh(task)

    # Reload with relationships
    task = (
        db.query(Task)
        .options(joinedload(Task.creator), joinedload(Task.assignee))
        .filter(Task.id == task.id)
        .first()
    )

    return task


# ============================================================================
# Task Deletion
# ============================================================================


def delete_task(db: Session, user: User, task_id: int) -> bool:
    """
    Delete a task.

    Business Rules:
        - Creator can delete their own task
        - Admin with "delete_tasks" permission can delete any task

    Args:
        db: Database session
        user: Current user
        task_id: Task ID

    Returns:
        bool: True if deleted

    Raises:
        ResourceNotFoundException: If task not found or not visible
        AuthorizationException: If user cannot delete task

    Security:
        - Check creator OR delete_tasks permission
        - Soft delete not implemented (hard delete)

    Examples:
        # Creator deletes their task
        >>> delete_task(db, creator_user, task_id)
        True

        # Admin deletes any task
        >>> delete_task(db, admin_user, task_id)
        True
    """
    # Get task
    task = get_task_by_id(db, user, task_id)
    if not task:
        raise ResourceNotFoundException("Task", task_id)

    # Check permissions
    user_permissions = getattr(user, "permissions", [])

    is_creator = task.created_by == user.id
    has_delete_permission = "delete_tasks" in user_permissions

    if not (is_creator or has_delete_permission):
        raise AuthorizationException(
            "Only task creator or users with delete_tasks permission can delete tasks"
        )

    # Delete task
    db.delete(task)
    db.commit()

    return True


# ============================================================================
# Task Assignment
# ============================================================================


def assign_task(db: Session, user: User, task_id: int, assigned_to_id: int) -> Task:
    """
    Assign task to a user.

    Business Rules:
        - User must be the creator of the task
        - User must have "assign_tasks" permission
        - Assigned user must exist

    Args:
        db: Database session
        user: Current user
        task_id: Task ID
        assigned_to_id: User ID to assign to

    Returns:
        Task: Updated task with new assignment

    Raises:
        ResourceNotFoundException: If task or user not found
        AuthorizationException: If user cannot assign tasks
        ValidationException: If assigned_to user doesn't exist

    Security:
        - Only creator can assign their tasks
        - Requires assign_tasks permission

    Examples:
        >>> task = assign_task(db, creator_user, task_id, assignee_id)
        >>> task.assigned_to == assignee_id
        True
    """
    # Get task
    task = get_task_by_id(db, user, task_id)
    if not task:
        raise ResourceNotFoundException("Task", task_id)

    # Verify user is creator
    if task.created_by != user.id:
        raise AuthorizationException("Only task creator can assign the task")

    # Verify user has assign_tasks permission
    user_permissions = getattr(user, "permissions", [])
    if "assign_tasks" not in user_permissions:
        raise AuthorizationException("You don't have permission to assign tasks")

    # Validate assigned_to user exists
    assignee = db.query(User).filter(User.id == assigned_to_id).first()
    if not assignee:
        raise ValidationException(
            f"User with ID {assigned_to_id} not found", source={"pointer": "/data/id"}
        )

    # Assign task
    task.assigned_to = assigned_to_id

    db.commit()
    db.refresh(task)

    # Reload with relationships
    task = (
        db.query(Task)
        .options(joinedload(Task.creator), joinedload(Task.assignee))
        .filter(Task.id == task.id)
        .first()
    )

    return task


def unassign_task(db: Session, user: User, task_id: int) -> Task:
    """
    Unassign task (set assigned_to to None).

    Business Rules:
        - User must be the creator of the task

    Args:
        db: Database session
        user: Current user
        task_id: Task ID

    Returns:
        Task: Updated task with assignment removed

    Raises:
        ResourceNotFoundException: If task not found
        AuthorizationException: If user is not the creator

    Examples:
        >>> task = unassign_task(db, creator_user, task_id)
        >>> task.assigned_to is None
        True
    """
    # Get task
    task = get_task_by_id(db, user, task_id)
    if not task:
        raise ResourceNotFoundException("Task", task_id)

    # Verify user is creator
    if task.created_by != user.id:
        raise AuthorizationException("Only task creator can unassign the task")

    # Unassign task
    task.assigned_to = None

    db.commit()
    db.refresh(task)

    # Reload with relationships
    task = (
        db.query(Task)
        .options(joinedload(Task.creator), joinedload(Task.assignee))
        .filter(Task.id == task.id)
        .first()
    )

    return task


# ============================================================================
# Statistics (Future Enhancement)
# ============================================================================


def get_task_stats(db: Session, user: User) -> Dict[str, Any]:
    """
    Get task statistics for user.

    Returns counts by status, created by user, assigned to user, etc.

    This is a future enhancement for dashboard views.
    """
    user_permissions = getattr(user, "permissions", [])

    stats = {
        "total": 0,
        "by_status": {"todo": 0, "in_progress": 0, "done": 0, "cancelled": 0},
        "created_by_me": 0,
        "assigned_to_me": 0,
    }

    # Apply same visibility rules as get_user_tasks
    query = db.query(Task)

    if "view_all_tasks" in user_permissions:
        pass
    elif "create_tasks" in user_permissions:
        query = query.filter(
            or_(Task.created_by == user.id, Task.assigned_to == user.id)
        )
    else:
        query = query.filter(Task.assigned_to == user.id)

    # Get counts
    all_tasks = query.all()
    stats["total"] = len(all_tasks)

    for task in all_tasks:
        stats["by_status"][task.status.value] += 1

        if task.created_by == user.id:
            stats["created_by_me"] += 1

        if task.assigned_to == user.id:
            stats["assigned_to_me"] += 1

    return stats


__all__ = [
    "get_user_tasks",
    "create_task",
    "get_task_by_id",
    "update_task",
    "delete_task",
    "assign_task",
    "unassign_task",
    "get_task_stats",
]
