"""
Task management API endpoints.

Implements complete CRUD operations with JSON:API v1.1 compliance:
    - List tasks with filtering, sorting, pagination
    - Create tasks
    - Get task by ID
    - Update tasks
    - Delete tasks
    - Assign/unassign tasks (relationship endpoints)

All endpoints enforce permission-based visibility and access control.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.core.exceptions import (AuthorizationException,
                                 ResourceNotFoundException,
                                 ValidationException)
from app.core.jsonapi_utils import (format_relationship_response,
                                    format_task_list_response,
                                    format_task_response)
from app.database import get_db
from app.models.task import TaskStatus
from app.models.user import User
from app.schemas.task import TaskCreate, TaskRelationshipUpdate, TaskUpdate
from app.services import task_service

router = APIRouter()


# ============================================================================
# GET /tasks - List tasks
# ============================================================================


@router.get("")
async def list_tasks(
    request: Request,
    # Pagination
    page_number: int = Query(default=1, ge=1, alias="page[number]"),
    page_size: int = Query(default=20, ge=1, le=100, alias="page[size]"),
    # Sorting
    sort: str = Query(default="-created_at"),
    # Filtering
    filter_status: Optional[TaskStatus] = Query(default=None, alias="filter[status]"),
    filter_created_by: Optional[int] = Query(
        default=None, ge=1, alias="filter[created_by]"
    ),
    filter_assigned_to: Optional[str] = Query(
        default=None, alias="filter[assigned_to]"
    ),
    filter_search: Optional[str] = Query(default=None, alias="filter[search]"),
    # Including relationships
    include: Optional[str] = Query(default=None),
    # Dependencies
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    List tasks with permission-based filtering.

    Query Parameters:
        - page[number]: Page number (default: 1)
        - page[size]: Items per page (default: 20, max: 100)
        - sort: Sort order (default: -created_at)
            Examples: "created_at", "-created_at", "title,-created_at"
        - filter[status]: Filter by status (todo, in_progress, done, cancelled)
        - filter[created_by]: Filter by creator user ID
        - filter[assigned_to]: Filter by assignee (user_id, "me", or "none")
        - filter[search]: Search in title and description
        - include: Include relationships (created_by, assigned_to)

    Permissions:
        - Any authenticated user can list tasks
        - Visibility filtered by permissions automatically

    Returns:
        JSON:API list response with tasks, pagination, and included resources

    Examples:
        # List first page
        GET /api/v1/tasks?page[number]=1&page[size]=20

        # Filter by status
        GET /api/v1/tasks?filter[status]=todo

        # Tasks assigned to me
        GET /api/v1/tasks?filter[assigned_to]=me

        # Include creator and assignee
        GET /api/v1/tasks?include=created_by,assigned_to

        # Search
        GET /api/v1/tasks?filter[search]=bug

        # Combine filters
        GET /api/v1/tasks?filter[status]=in_progress&filter[assigned_to]=me&sort=-created_at
    """
    # Build filters dict
    filters = {}
    if filter_status:
        filters["status"] = filter_status
    if filter_created_by:
        filters["created_by"] = filter_created_by
    if filter_assigned_to:
        filters["assigned_to"] = filter_assigned_to
    if filter_search:
        filters["search"] = filter_search

    # Get tasks with visibility filtering
    tasks, pagination_meta = task_service.get_user_tasks(
        db=db,
        user=current_user,
        filters=filters,
        sort=sort,
        page_number=page_number,
        page_size=page_size,
    )

    # Parse include parameter
    include_relationships = []
    if include:
        include_relationships = [rel.strip() for rel in include.split(",")]

    # Build query params for pagination links
    query_params = {}
    if filter_status:
        query_params["filter[status]"] = filter_status.value
    if filter_created_by:
        query_params["filter[created_by]"] = str(filter_created_by)
    if filter_assigned_to:
        query_params["filter[assigned_to]"] = filter_assigned_to
    if filter_search:
        query_params["filter[search]"] = filter_search
    if sort != "-created_at":
        query_params["sort"] = sort
    if include:
        query_params["include"] = include

    # Format response
    base_url = str(request.url).split("?")[0]
    response = format_task_list_response(
        tasks=tasks,
        pagination_meta=pagination_meta,
        base_url=base_url,
        query_params=query_params,
        include_relationships=include_relationships,
    )

    return response


# ============================================================================
# POST /tasks - Create task
# ============================================================================


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(require_permission("create_tasks")),
    db: Session = Depends(get_db),
):
    """
    Create a new task.

    Permissions:
        - Requires "create_tasks" permission

    Request Body:
        {
            "title": "Fix authentication bug",
            "description": "Users can't login with special chars",
            "assigned_to_id": 5  // optional
        }

    Returns:
        JSON:API response with created task (201 Created)
        Location header with task URL

    Business Logic:
        - Slug auto-generated from title
        - Creator set to current user
        - Default status: "todo"
        - Can optionally assign to another user

    Errors:
        - 400: Validation error (invalid data)
        - 403: Permission denied (no create_tasks permission)
        - 404: Assigned user not found

    Examples:
        # Create task
        POST /api/v1/tasks
        {
            "title": "Implement dark mode",
            "description": "Add dark mode toggle to settings"
        }

        # Create and assign
        POST /api/v1/tasks
        {
            "title": "Review PR #123",
            "assigned_to_id": 5
        }
    """
    try:
        # Create task
        task = task_service.create_task(
            db=db,
            user=current_user,
            title=task_data.title,
            description=task_data.description,
            assigned_to_id=task_data.assigned_to_id,
        )

        # Format response
        response = format_task_response(
            task, include_relationships=["created_by", "assigned_to"]
        )

        return response

    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ============================================================================
# GET /tasks/{task_id} - Get task by ID
# ============================================================================


@router.get("/{task_id}")
async def get_task(
    task_id: int,
    include: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get a single task by ID.

    Permissions:
        - Any authenticated user
        - Visibility rules applied (user must be able to see task)

    Path Parameters:
        - task_id: Task ID

    Query Parameters:
        - include: Include relationships (created_by, assigned_to)

    Returns:
        JSON:API response with task and included resources

    Errors:
        - 401: Not authenticated
        - 404: Task not found or not visible to user

    Examples:
        # Get task
        GET /api/v1/tasks/1

        # Include relationships
        GET /api/v1/tasks/1?include=created_by,assigned_to
    """
    # Get task (with visibility check)
    task = task_service.get_task_by_id(db, current_user, task_id)

    if not task:
        raise ResourceNotFoundException("Task", task_id)

    # Parse include parameter
    include_relationships = []
    if include:
        include_relationships = [rel.strip() for rel in include.split(",")]

    # Format response
    response = format_task_response(task, include_relationships=include_relationships)

    return response


# ============================================================================
# PATCH /tasks/{task_id} - Update task
# ============================================================================


@router.patch("/{task_id}")
async def update_task(
    task_id: int,
    task_data: TaskUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update a task.

    Permissions:
        - User must be the creator of the task

    Path Parameters:
        - task_id: Task ID

    Request Body (all fields optional):
        {
            "title": "Fix critical auth bug",
            "description": "Updated description",
            "status": "in_progress"
        }

    Returns:
        JSON:API response with updated task

    Business Logic:
        - Only creator can update
        - If title changes, slug is regenerated
        - Can update: title, description, status
        - Cannot update: created_by, assigned_to (use assignment endpoints)

    Errors:
        - 401: Not authenticated
        - 403: Not the creator
        - 404: Task not found or not visible

    Examples:
        # Update status
        PATCH /api/v1/tasks/1
        {"status": "in_progress"}

        # Update multiple fields
        PATCH /api/v1/tasks/1
        {
            "title": "Fix critical bug",
            "status": "in_progress"
        }
    """
    try:
        # Update task
        task = task_service.update_task(
            db=db,
            user=current_user,
            task_id=task_id,
            title=task_data.title,
            description=task_data.description,
            status=task_data.status,
        )

        # Format response
        response = format_task_response(
            task, include_relationships=["created_by", "assigned_to"]
        )

        return response

    except ResourceNotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except AuthorizationException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


# ============================================================================
# DELETE /tasks/{task_id} - Delete task
# ============================================================================


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Delete a task.

    Permissions:
        - User must be creator OR have "delete_tasks" permission

    Path Parameters:
        - task_id: Task ID

    Returns:
        204 No Content (empty response)

    Business Logic:
        - Creator can always delete their own task
        - Admin with delete_tasks permission can delete any task
        - Hard delete (not soft delete)

    Errors:
        - 401: Not authenticated
        - 403: Not authorized to delete
        - 404: Task not found or not visible

    Examples:
        # Delete task
        DELETE /api/v1/tasks/1
    """
    try:
        task_service.delete_task(db, current_user, task_id)
        return None  # 204 No Content

    except ResourceNotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except AuthorizationException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


# ============================================================================
# GET /tasks/{task_id}/relationships/assigned-to - Get assignment relationship
# ============================================================================


@router.get("/{task_id}/relationships/assigned-to")
async def get_task_assignment_relationship(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get task assignment relationship.

    Returns the assigned_to relationship in JSON:API format.

    Path Parameters:
        - task_id: Task ID

    Returns:
        {
            "data": {"type": "users", "id": "5"},  // or null if unassigned
            "links": {
                "self": "/api/v1/tasks/1/relationships/assigned-to",
                "related": "/api/v1/tasks/1/assigned-to"
            }
        }

    Errors:
        - 401: Not authenticated
        - 404: Task not found or not visible

    Examples:
        GET /api/v1/tasks/1/relationships/assigned-to
    """
    # Get task (with visibility check)
    task = task_service.get_task_by_id(db, current_user, task_id)

    if not task:
        raise ResourceNotFoundException("Task", task_id)

    # Format relationship response
    response = format_relationship_response(task, "assigned_to")

    return response


# ============================================================================
# PATCH /tasks/{task_id}/relationships/assigned-to - Assign/reassign task
# ============================================================================


@router.patch("/{task_id}/relationships/assigned-to")
async def update_task_assignment(
    task_id: int,
    relationship_data: TaskRelationshipUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Assign or unassign task.

    Permissions:
        - User must be creator AND have "assign_tasks" permission

    Path Parameters:
        - task_id: Task ID

    Request Body (JSON:API format):
        # Assign to user
        {
            "data": {"type": "users", "id": "5"}
        }

        # Unassign
        {
            "data": null
        }

    Returns:
        JSON:API relationship object

    Business Logic:
        - Only creator can assign their task
        - Requires assign_tasks permission
        - Assigned user must exist

    Errors:
        - 401: Not authenticated
        - 403: Not authorized (not creator or no permission)
        - 404: Task or user not found

    Examples:
        # Assign task
        PATCH /api/v1/tasks/1/relationships/assigned-to
        {"data": {"type": "users", "id": "5"}}

        # Unassign task
        PATCH /api/v1/tasks/1/relationships/assigned-to
        {"data": null}
    """
    try:
        if relationship_data.data is None:
            # Unassign task
            task = task_service.unassign_task(db, current_user, task_id)
        else:
            # Assign task
            if relationship_data.data.type != "users":
                raise ValidationException("Relationship type must be 'users'")

            try:
                assigned_to_id = int(relationship_data.data.id)
            except ValueError:
                raise ValidationException("Invalid user ID")

            task = task_service.assign_task(db, current_user, task_id, assigned_to_id)

        # Format relationship response
        response = format_relationship_response(task, "assigned_to")

        return response

    except ResourceNotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except AuthorizationException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValidationException as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ============================================================================
# DELETE /tasks/{task_id}/relationships/assigned-to - Unassign task
# ============================================================================


@router.delete(
    "/{task_id}/relationships/assigned-to", status_code=status.HTTP_204_NO_CONTENT
)
async def unassign_task(
    task_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Unassign task (set assigned_to to null).

    Permissions:
        - User must be the creator

    Path Parameters:
        - task_id: Task ID

    Returns:
        204 No Content

    Errors:
        - 401: Not authenticated
        - 403: Not the creator
        - 404: Task not found

    Examples:
        DELETE /api/v1/tasks/1/relationships/assigned-to
    """
    try:
        task_service.unassign_task(db, current_user, task_id)
        return None  # 204 No Content

    except ResourceNotFoundException as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except AuthorizationException as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


# ============================================================================
# Future Enhancements
# ============================================================================

# GET /tasks/{task_id}/created-by - Get creator resource
# GET /tasks/{task_id}/assigned-to - Get assignee resource
# GET /tasks/stats - Get task statistics
# POST /tasks/bulk - Bulk create tasks
# PATCH /tasks/bulk - Bulk update tasks
