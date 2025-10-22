"""
JSON:API formatting utilities for task resources.

Provides functions to format task data into JSON:API v1.1 compliant responses.
"""

from typing import Any, Dict, List, Optional

from app.models.task import Task
from app.models.user import User
from app.schemas.jsonapi import (JSONAPILinks, JSONAPIListResponse,
                                 JSONAPIMeta, JSONAPIPagination,
                                 JSONAPIRelationship, JSONAPIRelationshipLinks,
                                 JSONAPIResource, JSONAPIResourceIdentifier,
                                 JSONAPIResponse)


def format_task_resource(
    task: Task, include_relationships: List[str] = None
) -> JSONAPIResource:
    """
    Format a single task as JSON:API resource.

    Args:
        task: Task model instance
        include_relationships: List of relationships to include (created_by, assigned_to)

    Returns:
        JSONAPIResource: Formatted task resource

    Example Output:
        {
            "type": "tasks",
            "id": "1",
            "attributes": {
                "title": "Fix bug",
                "slug": "fix-bug",
                "description": "Fix auth bug",
                "status": "todo",
                "created_at": "2025-10-22T...",
                "updated_at": "2025-10-22T..."
            },
            "relationships": {
                "created_by": {...},
                "assigned_to": {...}
            },
            "links": {
                "self": "/api/v1/tasks/1"
            }
        }
    """
    if include_relationships is None:
        include_relationships = []

    # Format attributes
    attributes = {
        "title": task.title,
        "slug": task.slug,
        "description": task.description,
        "status": task.status.value,  # Enum to string
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "updated_at": task.updated_at.isoformat() if task.updated_at else None,
    }

    # Format relationships
    relationships = {}

    # created_by relationship (always present)
    created_by_data = JSONAPIResourceIdentifier(type="users", id=str(task.created_by))
    relationships["created_by"] = JSONAPIRelationship(
        data=created_by_data,
        links=JSONAPIRelationshipLinks(
            self=f"/api/v1/tasks/{task.id}/relationships/created-by",
            related=f"/api/v1/tasks/{task.id}/created-by",
        ),
    )

    # assigned_to relationship (nullable)
    if task.assigned_to is not None:
        assigned_to_data = JSONAPIResourceIdentifier(
            type="users", id=str(task.assigned_to)
        )
    else:
        assigned_to_data = None

    relationships["assigned_to"] = JSONAPIRelationship(
        data=assigned_to_data,
        links=JSONAPIRelationshipLinks(
            self=f"/api/v1/tasks/{task.id}/relationships/assigned-to",
            related=f"/api/v1/tasks/{task.id}/assigned-to",
        ),
    )

    # Format resource
    resource = JSONAPIResource(
        type="tasks",
        id=str(task.id),
        attributes=attributes,
        relationships=relationships,
        links={"self": f"/api/v1/tasks/{task.id}"},
    )

    return resource


def format_user_resource(user: User) -> JSONAPIResource:
    """
    Format a user as JSON:API resource (for included section).

    Args:
        user: User model instance

    Returns:
        JSONAPIResource: Formatted user resource

    Example Output:
        {
            "type": "users",
            "id": "1",
            "attributes": {
                "name": "John Doe",
                "email": "john@example.com"
            },
            "links": {
                "self": "/api/v1/users/1"
            }
        }
    """
    attributes = {"name": user.name, "email": user.email}

    resource = JSONAPIResource(
        type="users",
        id=str(user.id),
        attributes=attributes,
        links={"self": f"/api/v1/users/{user.id}"},
    )

    return resource


def format_task_response(
    task: Task, include_relationships: List[str] = None
) -> JSONAPIResponse:
    """
    Format single task as complete JSON:API response.

    Args:
        task: Task model instance
        include_relationships: List of relationships to include (created_by, assigned_to)

    Returns:
        JSONAPIResponse: Complete JSON:API response

    Example:
        >>> response = format_task_response(task, include_relationships=["created_by"])
        >>> response.data.type
        'tasks'
        >>> response.included[0].type
        'users'
    """
    if include_relationships is None:
        include_relationships = []

    # Format main resource
    resource = format_task_resource(task, include_relationships)

    # Build included resources
    included = []
    seen_users = set()

    # Include creator
    if "created_by" in include_relationships and task.creator:
        if task.creator.id not in seen_users:
            included.append(format_user_resource(task.creator))
            seen_users.add(task.creator.id)

    # Include assignee
    if "assigned_to" in include_relationships and task.assignee:
        if task.assignee.id not in seen_users:
            included.append(format_user_resource(task.assignee))
            seen_users.add(task.assignee.id)

    # Return response
    return JSONAPIResponse(data=resource, included=included if included else None)


def format_task_list_response(
    tasks: List[Task],
    pagination_meta: Dict[str, Any],
    base_url: str,
    query_params: Dict[str, Any] = None,
    include_relationships: List[str] = None,
) -> JSONAPIListResponse:
    """
    Format list of tasks as JSON:API response with pagination.

    Args:
        tasks: List of Task model instances
        pagination_meta: Pagination metadata from paginate_query()
        base_url: Base URL for pagination links
        query_params: Query parameters to preserve in pagination links
        include_relationships: List of relationships to include

    Returns:
        JSONAPIListResponse: Complete JSON:API list response

    Example:
        >>> tasks, meta = paginate_query(query, page_number=1, page_size=10)
        >>> response = format_task_list_response(
        ...     tasks, meta, "/api/v1/tasks",
        ...     include_relationships=["created_by", "assigned_to"]
        ... )
    """
    if include_relationships is None:
        include_relationships = []

    if query_params is None:
        query_params = {}

    # Format resources
    data = [format_task_resource(task, include_relationships) for task in tasks]

    # Build included resources
    included = []
    seen_users = set()

    # Collect all unique users from tasks
    for task in tasks:
        # Include creator
        if "created_by" in include_relationships and task.creator:
            if task.creator.id not in seen_users:
                included.append(format_user_resource(task.creator))
                seen_users.add(task.creator.id)

        # Include assignee
        if "assigned_to" in include_relationships and task.assignee:
            if task.assignee.id not in seen_users:
                included.append(format_user_resource(task.assignee))
                seen_users.add(task.assignee.id)

    # Build pagination links
    page_info = pagination_meta.get("page", {})
    page_number = page_info.get("number", 1)
    page_size = page_info.get("size", 20)
    total_pages = page_info.get("total_pages", 1)

    links = build_pagination_links(
        base_url=base_url,
        page_number=page_number,
        page_size=page_size,
        total_pages=total_pages,
        query_params=query_params,
    )

    # Build meta
    meta = JSONAPIMeta(
        total=pagination_meta.get("total"),
        page=JSONAPIPagination(
            number=page_number,
            size=page_size,
            total_pages=total_pages,
            total_items=pagination_meta.get("total"),
        ),
    )

    # Return response
    return JSONAPIListResponse(
        data=data,
        included=included if included else None,
        meta=meta,
        links=JSONAPILinks(**links),
    )


def build_pagination_links(
    base_url: str,
    page_number: int,
    page_size: int,
    total_pages: int,
    query_params: Dict[str, Any] = None,
) -> Dict[str, str]:
    """
    Build pagination links for JSON:API responses.

    Args:
        base_url: Base URL for the endpoint
        page_number: Current page number
        page_size: Items per page
        total_pages: Total number of pages
        query_params: Additional query parameters to preserve

    Returns:
        Dict[str, str]: Pagination links
    """
    if query_params is None:
        query_params = {}

    def build_url(page: int) -> str:
        """Helper to build URL with query parameters."""
        params = query_params.copy()
        params["page[number]"] = str(page)
        params["page[size]"] = str(page_size)

        # Build query string
        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        return f"{base_url}?{query_string}"

    # Build links
    links = {
        "self": build_url(page_number),
        "first": build_url(1),
        "last": build_url(total_pages),
    }

    # Add "next" link if not on last page
    if page_number < total_pages:
        links["next"] = build_url(page_number + 1)

    # Add "prev" link if not on first page
    if page_number > 1:
        links["prev"] = build_url(page_number - 1)

    return links


def format_relationship_response(task: Task, relationship_name: str) -> Dict[str, Any]:
    """
    Format relationship for relationship endpoints.

    Args:
        task: Task model instance
        relationship_name: Name of relationship (assigned_to, created_by)

    Returns:
        Dict: JSON:API relationship object

    Example:
        GET /api/v1/tasks/1/relationships/assigned-to
        {
            "data": {"type": "users", "id": "5"},
            "links": {
                "self": "/api/v1/tasks/1/relationships/assigned-to",
                "related": "/api/v1/tasks/1/assigned-to"
            }
        }
    """
    if relationship_name == "assigned_to":
        if task.assigned_to is not None:
            data = {"type": "users", "id": str(task.assigned_to)}
        else:
            data = None
    elif relationship_name == "created_by":
        data = {"type": "users", "id": str(task.created_by)}
    else:
        data = None

    return {
        "data": data,
        "links": {
            "self": f"/api/v1/tasks/{task.id}/relationships/{relationship_name}",
            "related": f"/api/v1/tasks/{task.id}/{relationship_name}",
        },
    }


__all__ = [
    "format_task_resource",
    "format_user_resource",
    "format_task_response",
    "format_task_list_response",
    "build_pagination_links",
    "format_relationship_response",
]
