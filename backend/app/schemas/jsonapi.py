"""
JSON:API v1.1 compliant Pydantic schemas.

Implements the JSON:API specification for request and response formatting.
See: https://jsonapi.org/format/

Key Concepts:
    - Resource Objects: type, id, attributes, relationships, links
    - Relationships: links to related resources
    - Included: side-loaded related resources
    - Meta: non-standard metadata
    - Links: URLs for pagination and resource access
"""

from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


class JSONAPILink(BaseModel):
    """
    JSON:API link object.

    Can be either a string URL or an object with additional metadata.
    """

    href: Optional[str] = None
    meta: Optional[Dict[str, Any]] = None


class JSONAPIRelationshipLinks(BaseModel):
    """
    Links for a relationship object.

    Attributes:
        self: Link to the relationship itself
        related: Link to the related resource(s)
    """

    self: Optional[str] = Field(None, description="Link to the relationship itself")
    related: Optional[str] = Field(None, description="Link to related resource(s)")


class JSONAPIResourceIdentifier(BaseModel):
    """
    Resource identifier object.

    Used in relationships to identify related resources.

    Attributes:
        type: Resource type (e.g., "users", "tasks")
        id: Resource ID as string
    """

    type: str = Field(..., description="Resource type")
    id: str = Field(..., description="Resource ID")


class JSONAPIRelationship(BaseModel):
    """
    Relationship object linking resources.

    Attributes:
        data: Related resource identifier(s) or None
        links: Links to relationship and related resources
        meta: Non-standard metadata
    """

    data: Optional[
        Union[JSONAPIResourceIdentifier, List[JSONAPIResourceIdentifier]]
    ] = Field(None, description="Related resource identifier(s)")
    links: Optional[JSONAPIRelationshipLinks] = None
    meta: Optional[Dict[str, Any]] = None


class JSONAPIResource(BaseModel):
    """
    JSON:API resource object.

    Primary data structure for resources in JSON:API.

    Attributes:
        type: Resource type (e.g., "users", "tasks")
        id: Resource ID as string (required for responses, optional for creation)
        attributes: Resource attributes (all fields except id)
        relationships: Related resources
        links: Links related to this resource
        meta: Non-standard metadata

    Example:
        {
            "type": "users",
            "id": "1",
            "attributes": {
                "name": "John Doe",
                "email": "john@example.com",
                "created_at": "2025-10-21T10:00:00Z"
            },
            "relationships": {
                "roles": {
                    "data": [{"type": "roles", "id": "2"}]
                }
            },
            "links": {
                "self": "/api/v1/users/1"
            }
        }
    """

    type: str = Field(..., description="Resource type")
    id: Optional[str] = Field(None, description="Resource ID")
    attributes: Dict[str, Any] = Field(..., description="Resource attributes")
    relationships: Optional[Dict[str, JSONAPIRelationship]] = None
    links: Optional[Dict[str, Union[str, JSONAPILink]]] = None
    meta: Optional[Dict[str, Any]] = None


class JSONAPIPagination(BaseModel):
    """
    Pagination metadata.

    Attributes:
        number: Current page number
        size: Number of items per page
        total_pages: Total number of pages
        total_items: Total number of items (optional)
    """

    number: int = Field(..., ge=1, description="Current page number")
    size: int = Field(..., ge=1, le=100, description="Items per page")
    total_pages: int = Field(..., ge=0, description="Total pages")
    total_items: Optional[int] = Field(None, ge=0, description="Total items")


class JSONAPIMeta(BaseModel):
    """
    Metadata for JSON:API responses.

    Attributes:
        total: Total number of resources (for lists)
        page: Pagination information
        **extra: Additional metadata fields
    """

    total: Optional[int] = Field(None, description="Total number of resources")
    page: Optional[JSONAPIPagination] = None

    class Config:
        extra = "allow"  # Allow additional fields


class JSONAPILinks(BaseModel):
    """
    Links for JSON:API responses.

    Used for pagination and navigation.

    Attributes:
        self: Link to current page
        first: Link to first page
        last: Link to last page
        prev: Link to previous page (null if on first page)
        next: Link to next page (null if on last page)
    """

    self: Optional[str] = None
    first: Optional[str] = None
    last: Optional[str] = None
    prev: Optional[str] = None
    next: Optional[str] = None


class JSONAPIResponse(BaseModel):
    """
    JSON:API response for single resource.

    Top-level JSON:API document structure.

    Attributes:
        data: Primary resource object
        included: Related resources (side-loaded)
        meta: Metadata
        links: Links related to the response
        jsonapi: JSON:API version info (optional)

    Example:
        {
            "data": {
                "type": "users",
                "id": "1",
                "attributes": {...}
            },
            "included": [...],
            "meta": {...},
            "links": {"self": "/api/v1/users/1"}
        }
    """

    data: JSONAPIResource
    included: Optional[List[JSONAPIResource]] = None
    meta: Optional[JSONAPIMeta] = None
    links: Optional[JSONAPILinks] = None
    jsonapi: Optional[Dict[str, str]] = Field(
        default={"version": "1.1"}, description="JSON:API version"
    )


class JSONAPIListResponse(BaseModel):
    """
    JSON:API response for resource collections.

    Top-level JSON:API document structure for lists.

    Attributes:
        data: Array of resource objects
        included: Related resources (side-loaded)
        meta: Metadata (pagination, totals)
        links: Pagination links
        jsonapi: JSON:API version info (optional)

    Example:
        {
            "data": [
                {"type": "users", "id": "1", "attributes": {...}},
                {"type": "users", "id": "2", "attributes": {...}}
            ],
            "meta": {
                "total": 2,
                "page": {"number": 1, "size": 10, "total_pages": 1}
            },
            "links": {
                "self": "/api/v1/users?page[number]=1",
                "first": "/api/v1/users?page[number]=1",
                "last": "/api/v1/users?page[number]=1"
            }
        }
    """

    data: List[JSONAPIResource]
    included: Optional[List[JSONAPIResource]] = None
    meta: Optional[JSONAPIMeta] = None
    links: Optional[JSONAPILinks] = None
    jsonapi: Optional[Dict[str, str]] = Field(
        default={"version": "1.1"}, description="JSON:API version"
    )


class JSONAPIErrorSource(BaseModel):
    """
    Source of an error.

    Attributes:
        pointer: JSON Pointer to the field causing the error
        parameter: Query parameter causing the error
    """

    pointer: Optional[str] = Field(None, description="JSON Pointer to error location")
    parameter: Optional[str] = Field(None, description="Query parameter name")


class JSONAPIError(BaseModel):
    """
    JSON:API error object.

    Attributes:
        status: HTTP status code as string
        code: Application-specific error code
        title: Short, human-readable summary
        detail: Detailed explanation
        source: Source of the error
        meta: Additional metadata

    Example:
        {
            "status": "422",
            "code": "VALIDATION_ERROR",
            "title": "Invalid Attribute",
            "detail": "Email must be a valid email address",
            "source": {"pointer": "/data/attributes/email"}
        }
    """

    status: str = Field(..., description="HTTP status code")
    code: Optional[str] = Field(None, description="Application-specific error code")
    title: str = Field(..., description="Short summary of the error")
    detail: str = Field(..., description="Detailed explanation")
    source: Optional[JSONAPIErrorSource] = None
    meta: Optional[Dict[str, Any]] = None


class JSONAPIErrorResponse(BaseModel):
    """
    JSON:API error response.

    Top-level error document structure.

    Attributes:
        errors: Array of error objects
        meta: Additional metadata
        jsonapi: JSON:API version info

    Example:
        {
            "errors": [
                {
                    "status": "401",
                    "code": "AUTHENTICATION_REQUIRED",
                    "title": "Authentication Required",
                    "detail": "You must be logged in"
                }
            ]
        }
    """

    errors: List[JSONAPIError]
    meta: Optional[Dict[str, Any]] = None
    jsonapi: Optional[Dict[str, str]] = Field(
        default={"version": "1.1"}, description="JSON:API version"
    )
