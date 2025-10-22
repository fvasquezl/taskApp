"""
Core utility functions for the application.

Provides:
    - Slug generation with uniqueness checks
    - Pagination helpers for SQLAlchemy queries
    - Query filtering utilities
"""

import re
from typing import Any, Dict, List, Tuple

from sqlalchemy.orm import Query, Session

from app.models.task import Task


def slugify(text: str) -> str:
    """
    Convert text to URL-friendly slug.

    Process:
        1. Convert to lowercase
        2. Replace spaces with hyphens
        3. Remove special characters (keep only alphanumeric and hyphens)
        4. Remove multiple consecutive hyphens
        5. Strip leading/trailing hyphens

    Args:
        text: Text to slugify

    Returns:
        str: Slugified text

    Examples:
        >>> slugify("Hello World")
        'hello-world'
        >>> slugify("Hello   World!!!")
        'hello-world'
        >>> slugify("Café-Français")
        'caf-franais'
    """
    # Convert to lowercase
    text = text.lower()

    # Remove special characters (keep alphanumeric, spaces, hyphens)
    text = re.sub(r"[^a-z0-9\s-]", "", text)

    # Replace spaces with hyphens
    text = re.sub(r"[\s]+", "-", text)

    # Remove multiple consecutive hyphens
    text = re.sub(r"-+", "-", text)

    # Strip leading/trailing hyphens
    text = text.strip("-")

    return text


def generate_slug(title: str, db: Session, task_id: int = None) -> str:
    """
    Generate unique slug from title with collision handling.

    Algorithm:
        1. Slugify the title
        2. Check if slug exists in database
        3. If exists, append counter (-2, -3, etc.)
        4. Repeat until unique slug is found

    Args:
        title: Task title to slugify
        db: Database session
        task_id: Task ID to exclude from uniqueness check (for updates)

    Returns:
        str: Unique slug

    Edge Cases:
        - Empty title → "task"
        - Title with only special chars → "task"
        - Very long title → Truncated to 200 chars
        - Collisions → Append counter

    Examples:
        >>> generate_slug("Fix bug in auth", db)
        'fix-bug-in-auth'
        >>> generate_slug("Fix bug in auth", db)  # Second time
        'fix-bug-in-auth-2'

    Security Notes:
        - No SQL injection risk (uses ORM)
        - Handles Unicode gracefully
    """
    # Slugify title
    base_slug = slugify(title)

    # Handle edge cases
    if not base_slug:
        base_slug = "task"

    # Truncate to reasonable length (leave room for counter)
    if len(base_slug) > 200:
        base_slug = base_slug[:200]

    slug = base_slug
    counter = 2

    # Check uniqueness and add counter if needed
    while True:
        # Query to check if slug exists
        query = db.query(Task).filter(Task.slug == slug)

        # Exclude current task if updating
        if task_id is not None:
            query = query.filter(Task.id != task_id)

        # If slug doesn't exist, we're done
        if not query.first():
            return slug

        # Collision: append counter
        slug = f"{base_slug}-{counter}"
        counter += 1

        # Safety: prevent infinite loop (though unlikely)
        if counter > 10000:
            # Fallback: append timestamp
            import time

            slug = f"{base_slug}-{int(time.time())}"
            return slug


def paginate_query(
    query: Query, page_number: int = 1, page_size: int = 20
) -> Tuple[List, Dict[str, Any]]:
    """
    Apply pagination to SQLAlchemy query.

    Args:
        query: SQLAlchemy query object
        page_number: Page number (1-indexed)
        page_size: Number of items per page (max: 100)

    Returns:
        Tuple[List, Dict]: (items, pagination_meta)

    Pagination Meta Structure:
        {
            "total": 50,              # Total number of items
            "page": {
                "number": 1,          # Current page
                "size": 20,           # Items per page
                "total_pages": 3      # Total pages
            }
        }

    Validation:
        - page_number: minimum 1
        - page_size: minimum 1, maximum 100

    Examples:
        >>> query = db.query(Task)
        >>> items, meta = paginate_query(query, page_number=1, page_size=10)
        >>> meta
        {'total': 25, 'page': {'number': 1, 'size': 10, 'total_pages': 3}}

    Performance Notes:
        - Uses COUNT(*) to get total (cached in most databases)
        - Uses LIMIT/OFFSET for pagination (efficient with indexes)
    """
    # Validate page_number
    if page_number < 1:
        page_number = 1

    # Validate and cap page_size
    if page_size < 1:
        page_size = 1
    elif page_size > 100:
        page_size = 100

    # Get total count
    total = query.count()

    # Calculate total pages
    total_pages = (total + page_size - 1) // page_size  # Ceiling division
    if total_pages < 1:
        total_pages = 1

    # Ensure page_number doesn't exceed total_pages
    if page_number > total_pages:
        page_number = total_pages

    # Calculate offset
    offset = (page_number - 1) * page_size

    # Apply pagination to query
    items = query.limit(page_size).offset(offset).all()

    # Build pagination metadata
    pagination_meta = {
        "total": total,
        "page": {
            "number": page_number,
            "size": page_size,
            "total_pages": total_pages,
            "total_items": total,
        },
    }

    return items, pagination_meta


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
        base_url: Base URL for the endpoint (e.g., "/api/v1/tasks")
        page_number: Current page number
        page_size: Items per page
        total_pages: Total number of pages
        query_params: Additional query parameters to preserve (filters, sort, etc.)

    Returns:
        Dict[str, str]: Pagination links (self, first, last, next, prev)

    Link Structure:
        {
            "self": "/api/v1/tasks?page[number]=2&page[size]=10",
            "first": "/api/v1/tasks?page[number]=1&page[size]=10",
            "last": "/api/v1/tasks?page[number]=5&page[size]=10",
            "next": "/api/v1/tasks?page[number]=3&page[size]=10",
            "prev": "/api/v1/tasks?page[number]=1&page[size]=10"
        }

    Notes:
        - "next" is null if on last page
        - "prev" is null if on first page
        - Preserves other query parameters (filters, sort)

    Examples:
        >>> build_pagination_links("/api/v1/tasks", 2, 10, 5)
        {'self': '...', 'first': '...', 'last': '...', 'next': '...', 'prev': '...'}
    """
    # Initialize query parameters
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


def apply_sorting(query: Query, sort: str, model: type) -> Query:
    """
    Apply sorting to SQLAlchemy query.

    Args:
        query: SQLAlchemy query object
        sort: Sort string (comma-separated fields, prefix with "-" for desc)
        model: SQLAlchemy model class

    Returns:
        Query: Query with sorting applied

    Sort Format (JSON:API spec):
        - "created_at" → ascending
        - "-created_at" → descending
        - "title,-created_at" → multiple sorts

    Examples:
        >>> query = db.query(Task)
        >>> query = apply_sorting(query, "-created_at", Task)
        >>> query = apply_sorting(query, "status,-created_at", Task)

    Validation:
        - Only allows sorting on existing model attributes
        - Ignores invalid field names (security)
    """
    if not sort:
        return query

    # Split by comma
    sort_fields = sort.split(",")

    for field in sort_fields:
        field = field.strip()

        # Check for descending order
        if field.startswith("-"):
            field_name = field[1:]
            descending = True
        else:
            field_name = field
            descending = False

        # Validate field exists on model
        if not hasattr(model, field_name):
            # Skip invalid fields (security)
            continue

        # Get model attribute
        column = getattr(model, field_name)

        # Apply sorting
        if descending:
            query = query.order_by(column.desc())
        else:
            query = query.order_by(column.asc())

    return query


__all__ = [
    "slugify",
    "generate_slug",
    "paginate_query",
    "build_pagination_links",
    "apply_sorting",
]
