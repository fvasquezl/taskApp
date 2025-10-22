"""
Task Pydantic schemas for request/response validation.

Provides schemas for:
    - Task creation and updates
    - Task responses (JSON:API format)
    - Task filtering and sorting
    - Task assignment
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class TaskStatus(str, Enum):
    """Task status enumeration."""

    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


# ============================================================================
# Base Schemas
# ============================================================================


class TaskBase(BaseModel):
    """Base task schema with common fields."""

    title: str = Field(..., min_length=3, max_length=200, description="Task title")
    description: Optional[str] = Field(None, description="Task description")
    status: TaskStatus = Field(default=TaskStatus.TODO, description="Task status")


class TaskCreate(BaseModel):
    """
    Schema for creating a new task.

    Fields:
        title: Task title (3-200 chars)
        description: Task description (optional)
        assigned_to_id: User ID to assign task to (optional)

    Validation:
        - Title is required and must be 3-200 characters
        - Description is optional
        - assigned_to_id must be a positive integer if provided

    Example:
        {
            "title": "Fix authentication bug",
            "description": "Users can't login with special chars in password",
            "assigned_to_id": 5
        }
    """

    title: str = Field(..., min_length=3, max_length=200)
    description: Optional[str] = None
    assigned_to_id: Optional[int] = Field(None, gt=0)

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        """Validate title is not just whitespace."""
        if not v or not v.strip():
            raise ValueError("Title cannot be empty or whitespace")
        return v.strip()


class TaskUpdate(BaseModel):
    """
    Schema for updating a task.

    All fields are optional. Only provided fields will be updated.

    Fields:
        title: New task title (optional)
        description: New task description (optional)
        status: New task status (optional)

    Example:
        {
            "title": "Fix critical auth bug",
            "status": "in_progress"
        }
    """

    title: Optional[str] = Field(None, min_length=3, max_length=200)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: Optional[str]) -> Optional[str]:
        """Validate title is not just whitespace if provided."""
        if v is not None:
            if not v.strip():
                raise ValueError("Title cannot be empty or whitespace")
            return v.strip()
        return v


# ============================================================================
# Response Schemas
# ============================================================================


class TaskResponse(BaseModel):
    """
    Task response schema (basic, non-JSON:API).

    For internal use or simplified responses.
    """

    id: int
    title: str
    slug: str
    description: Optional[str]
    status: TaskStatus
    created_by: int
    assigned_to: Optional[int]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TaskWithRelations(TaskResponse):
    """Task response with creator and assignee information."""

    creator_name: Optional[str] = None
    creator_email: Optional[str] = None
    assignee_name: Optional[str] = None
    assignee_email: Optional[str] = None


# ============================================================================
# Filter and Query Schemas
# ============================================================================


class TaskFilters(BaseModel):
    """
    Schema for task filtering query parameters.

    Filters:
        status: Filter by task status
        created_by: Filter by creator user ID
        assigned_to: Filter by assignee (user ID, "me", or "none")
        search: Search in title and description

    Examples:
        ?filter[status]=todo
        ?filter[created_by]=5
        ?filter[assigned_to]=me
        ?filter[assigned_to]=none  (unassigned tasks)
        ?filter[search]=auth bug
    """

    status: Optional[TaskStatus] = None
    created_by: Optional[int] = Field(None, gt=0)
    assigned_to: Optional[str] = None  # Can be user_id, "me", or "none"
    search: Optional[str] = None


class TaskSort(BaseModel):
    """
    Schema for task sorting.

    Sort Fields:
        - created_at (default: descending)
        - updated_at
        - title
        - status

    Format:
        - Ascending: "created_at"
        - Descending: "-created_at"
        - Multiple: "status,-created_at"

    Examples:
        ?sort=-created_at          (newest first)
        ?sort=title                (alphabetical)
        ?sort=status,-created_at   (by status, then newest)
    """

    sort: str = Field(default="-created_at", description="Sort order")


class TaskPagination(BaseModel):
    """
    Schema for pagination parameters.

    Parameters:
        page[number]: Page number (1-indexed)
        page[size]: Items per page (max: 100)

    Examples:
        ?page[number]=1&page[size]=20
        ?page[number]=2&page[size]=50
    """

    page_number: int = Field(default=1, ge=1, alias="page[number]")
    page_size: int = Field(default=20, ge=1, le=100, alias="page[size]")

    class Config:
        populate_by_name = True


# ============================================================================
# Assignment Schemas
# ============================================================================


class TaskAssignment(BaseModel):
    """
    Schema for assigning a task to a user.

    Fields:
        assigned_to_id: User ID to assign task to

    Example:
        {
            "assigned_to_id": 5
        }
    """

    assigned_to_id: int = Field(..., gt=0, description="User ID to assign task to")


class TaskUnassignment(BaseModel):
    """
    Schema for unassigning a task.

    This is implicitly handled by setting assigned_to_id to null,
    but can be used for explicit unassignment endpoints.
    """

    pass


# ============================================================================
# Relationship Schemas (JSON:API)
# ============================================================================


class RelationshipData(BaseModel):
    """JSON:API relationship data."""

    type: str
    id: str


class TaskRelationshipUpdate(BaseModel):
    """
    Schema for updating task relationships (JSON:API format).

    Used for PATCH /tasks/{id}/relationships/assigned-to

    Example (assign):
        {
            "data": {
                "type": "users",
                "id": "5"
            }
        }

    Example (unassign):
        {
            "data": null
        }
    """

    data: Optional[RelationshipData] = None


class TaskRelationshipResponse(BaseModel):
    """
    Response schema for relationship endpoints.

    Example:
        {
            "data": {"type": "users", "id": "5"},
            "links": {
                "self": "/api/v1/tasks/1/relationships/assigned-to",
                "related": "/api/v1/tasks/1/assigned-to"
            }
        }
    """

    data: Optional[RelationshipData] = None
    links: dict


# ============================================================================
# Query Parameter Schemas
# ============================================================================


class TaskQueryParams(BaseModel):
    """
    Combined query parameters for task list endpoint.

    Parameters:
        page[number]: Page number
        page[size]: Items per page
        sort: Sort order
        filter[status]: Status filter
        filter[created_by]: Creator filter
        filter[assigned_to]: Assignee filter
        filter[search]: Search filter
        include: Relationships to include (comma-separated)

    Example:
        ?page[number]=1
        &page[size]=20
        &sort=-created_at
        &filter[status]=todo
        &filter[assigned_to]=me
        &include=created_by,assigned_to
    """

    # Pagination
    page_number: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)

    # Sorting
    sort: str = Field(default="-created_at")

    # Filtering
    filter_status: Optional[TaskStatus] = None
    filter_created_by: Optional[int] = Field(None, gt=0)
    filter_assigned_to: Optional[str] = None
    filter_search: Optional[str] = None

    # Including relationships
    include: Optional[str] = None  # Comma-separated: "created_by,assigned_to"

    def get_include_list(self) -> List[str]:
        """Parse include parameter into list."""
        if not self.include:
            return []
        return [rel.strip() for rel in self.include.split(",")]


# ============================================================================
# Statistics Schemas
# ============================================================================


class TaskStats(BaseModel):
    """
    Task statistics schema.

    For future enhancement: GET /api/v1/tasks/stats
    """

    total: int
    by_status: dict  # {"todo": 5, "in_progress": 3, "done": 10}
    created_by_me: int
    assigned_to_me: int


__all__ = [
    "TaskStatus",
    "TaskBase",
    "TaskCreate",
    "TaskUpdate",
    "TaskResponse",
    "TaskWithRelations",
    "TaskFilters",
    "TaskSort",
    "TaskPagination",
    "TaskAssignment",
    "TaskUnassignment",
    "TaskRelationshipUpdate",
    "TaskRelationshipResponse",
    "TaskQueryParams",
    "TaskStats",
    "RelationshipData",
]
