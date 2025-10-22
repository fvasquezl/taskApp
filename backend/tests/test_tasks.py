"""
Comprehensive tests for task management API.

Tests cover:
    - Task creation with permissions
    - Task visibility rules (THE MOST CRITICAL)
    - Task CRUD operations
    - Task assignment
    - Filtering, sorting, pagination
    - JSON:API compliance
    - Business rule enforcement
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.utils import generate_slug
from app.models.task import Task, TaskStatus
from app.services import task_service

# ============================================================================
# Task Creation Tests
# ============================================================================


def test_create_task_with_permission(client: TestClient, manager_token: str):
    """Test creating a task with create_tasks permission."""
    response = client.post(
        "/api/v1/tasks",
        json={"title": "Test Task", "description": "Test description"},
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["data"]["type"] == "tasks"
    assert data["data"]["attributes"]["title"] == "Test Task"
    assert data["data"]["attributes"]["slug"] == "test-task"
    assert data["data"]["attributes"]["status"] == "todo"


def test_create_task_without_permission(client: TestClient, member_token: str):
    """Test creating a task without create_tasks permission (403)."""
    response = client.post(
        "/api/v1/tasks",
        json={"title": "Test Task", "description": "Test description"},
        headers={"Authorization": f"Bearer {member_token}"},
    )

    assert response.status_code == 403


def test_create_task_with_assignment(
    client: TestClient, manager_token: str, member_user
):
    """Test creating a task and assigning it to another user."""
    response = client.post(
        "/api/v1/tasks",
        json={
            "title": "Assigned Task",
            "description": "Task assigned to member",
            "assigned_to_id": member_user.id,
        },
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["data"]["relationships"]["assigned_to"]["data"]["id"] == str(
        member_user.id
    )


def test_create_task_with_invalid_assignee(client: TestClient, manager_token: str):
    """Test creating a task with non-existent assignee (400)."""
    response = client.post(
        "/api/v1/tasks",
        json={"title": "Invalid Assignment", "assigned_to_id": 99999},
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 400


# ============================================================================
# Task Visibility Tests (CRITICAL)
# ============================================================================


def test_manager_sees_created_tasks(
    client: TestClient, db: Session, manager_user, manager_token: str
):
    """Manager with create_tasks sees tasks they created."""
    # Create task as manager
    task = task_service.create_task(db, manager_user, "Manager Task")

    # List tasks
    response = client.get(
        "/api/v1/tasks", headers={"Authorization": f"Bearer {manager_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    task_ids = [int(t["id"]) for t in data["data"]]
    assert task.id in task_ids


def test_manager_sees_assigned_tasks(
    client: TestClient, db: Session, admin_user, manager_user, manager_token: str
):
    """Manager with create_tasks sees tasks assigned to them."""
    # Admin creates task assigned to manager
    task = task_service.create_task(
        db, admin_user, "Admin Task", assigned_to_id=manager_user.id
    )

    # Manager lists tasks
    response = client.get(
        "/api/v1/tasks", headers={"Authorization": f"Bearer {manager_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    task_ids = [int(t["id"]) for t in data["data"]]
    assert task.id in task_ids


def test_member_sees_only_assigned_tasks(
    client: TestClient, db: Session, manager_user, member_user, member_token: str
):
    """Member without create_tasks sees ONLY tasks assigned to them."""
    # Manager creates unassigned task
    unassigned_task = task_service.create_task(db, manager_user, "Unassigned Task")

    # Manager creates task assigned to member
    assigned_task = task_service.create_task(
        db, manager_user, "Assigned Task", assigned_to_id=member_user.id
    )

    # Member lists tasks
    response = client.get(
        "/api/v1/tasks", headers={"Authorization": f"Bearer {member_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    task_ids = [int(t["id"]) for t in data["data"]]

    # Should see assigned task
    assert assigned_task.id in task_ids

    # Should NOT see unassigned task
    assert unassigned_task.id not in task_ids


def test_admin_sees_all_tasks(
    client: TestClient, db: Session, admin_user, manager_user, admin_token: str
):
    """Admin with view_all_tasks sees ALL tasks."""
    # Create tasks from different users
    admin_task = task_service.create_task(db, admin_user, "Admin Task")
    manager_task = task_service.create_task(db, manager_user, "Manager Task")

    # Admin lists tasks
    response = client.get(
        "/api/v1/tasks", headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    task_ids = [int(t["id"]) for t in data["data"]]

    # Should see both
    assert admin_task.id in task_ids
    assert manager_task.id in task_ids


# ============================================================================
# Task Retrieval Tests
# ============================================================================


def test_get_task_by_id_as_creator(
    client: TestClient, db: Session, manager_user, manager_token: str
):
    """Creator can get their task by ID."""
    task = task_service.create_task(db, manager_user, "My Task")

    response = client.get(
        f"/api/v1/tasks/{task.id}", headers={"Authorization": f"Bearer {manager_token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert int(data["data"]["id"]) == task.id


def test_get_task_by_id_as_assignee(
    client: TestClient, db: Session, manager_user, member_user, member_token: str
):
    """Assignee can get task assigned to them."""
    task = task_service.create_task(
        db, manager_user, "Assigned Task", assigned_to_id=member_user.id
    )

    response = client.get(
        f"/api/v1/tasks/{task.id}", headers={"Authorization": f"Bearer {member_token}"}
    )

    assert response.status_code == 200


def test_get_task_unauthorized(
    client: TestClient, db: Session, manager_user, member_user, member_token: str
):
    """User cannot get task they don't have access to (404)."""
    # Manager creates unassigned task
    task = task_service.create_task(db, manager_user, "Private Task")

    # Member tries to access it
    response = client.get(
        f"/api/v1/tasks/{task.id}", headers={"Authorization": f"Bearer {member_token}"}
    )

    # Should return 404 (not 403 to avoid info leakage)
    assert response.status_code == 404


# ============================================================================
# Task Update Tests
# ============================================================================


def test_update_task_as_creator(
    client: TestClient, db: Session, manager_user, manager_token: str
):
    """Creator can update their task."""
    task = task_service.create_task(db, manager_user, "Original Title")

    response = client.patch(
        f"/api/v1/tasks/{task.id}",
        json={"title": "Updated Title", "status": "in_progress"},
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["data"]["attributes"]["title"] == "Updated Title"
    assert data["data"]["attributes"]["status"] == "in_progress"
    assert data["data"]["attributes"]["slug"] == "updated-title"


def test_update_task_not_creator(
    client: TestClient, db: Session, manager_user, member_user, member_token: str
):
    """Non-creator cannot update task (403)."""
    task = task_service.create_task(
        db, manager_user, "Manager Task", assigned_to_id=member_user.id
    )

    response = client.patch(
        f"/api/v1/tasks/{task.id}",
        json={"status": "done"},
        headers={"Authorization": f"Bearer {member_token}"},
    )

    assert response.status_code == 403


# ============================================================================
# Task Deletion Tests
# ============================================================================


def test_delete_task_as_creator(
    client: TestClient, db: Session, manager_user, manager_token: str
):
    """Creator can delete their task."""
    task = task_service.create_task(db, manager_user, "Delete Me")

    response = client.delete(
        f"/api/v1/tasks/{task.id}", headers={"Authorization": f"Bearer {manager_token}"}
    )

    assert response.status_code == 204

    # Verify deleted
    deleted_task = db.query(Task).filter(Task.id == task.id).first()
    assert deleted_task is None


def test_delete_task_as_admin(
    client: TestClient, db: Session, manager_user, admin_token: str
):
    """Admin with delete_tasks can delete any task."""
    task = task_service.create_task(db, manager_user, "Manager Task")

    response = client.delete(
        f"/api/v1/tasks/{task.id}", headers={"Authorization": f"Bearer {admin_token}"}
    )

    assert response.status_code == 204


def test_delete_task_unauthorized(
    client: TestClient, db: Session, manager_user, member_token: str
):
    """Non-creator without delete_tasks cannot delete task."""
    task = task_service.create_task(db, manager_user, "Protected Task")

    response = client.delete(
        f"/api/v1/tasks/{task.id}", headers={"Authorization": f"Bearer {member_token}"}
    )

    assert response.status_code in [403, 404]


# ============================================================================
# Task Assignment Tests
# ============================================================================


def test_assign_task(
    client: TestClient, db: Session, manager_user, member_user, manager_token: str
):
    """Creator with assign_tasks can assign task."""
    task = task_service.create_task(db, manager_user, "Unassigned Task")

    response = client.patch(
        f"/api/v1/tasks/{task.id}/relationships/assigned-to",
        json={"data": {"type": "users", "id": str(member_user.id)}},
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["data"]["id"] == str(member_user.id)


def test_unassign_task(
    client: TestClient, db: Session, manager_user, member_user, manager_token: str
):
    """Creator can unassign task."""
    task = task_service.create_task(
        db, manager_user, "Assigned Task", assigned_to_id=member_user.id
    )

    response = client.patch(
        f"/api/v1/tasks/{task.id}/relationships/assigned-to",
        json={"data": None},
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["data"] is None


def test_assign_task_not_creator(
    client: TestClient,
    db: Session,
    manager_user,
    member_user,
    member_token: str,
    admin_user,
):
    """Non-creator cannot assign task."""
    task = task_service.create_task(db, manager_user, "Manager Task")

    response = client.patch(
        f"/api/v1/tasks/{task.id}/relationships/assigned-to",
        json={"data": {"type": "users", "id": str(admin_user.id)}},
        headers={"Authorization": f"Bearer {member_token}"},
    )

    assert response.status_code in [403, 404]


# ============================================================================
# Filtering Tests
# ============================================================================


def test_filter_by_status(
    client: TestClient, db: Session, manager_user, manager_token: str
):
    """Test filtering tasks by status."""
    # Create tasks with different statuses
    task_service.create_task(db, manager_user, "Todo Task")
    in_progress = task_service.create_task(db, manager_user, "In Progress Task")
    task_service.update_task(
        db, manager_user, in_progress.id, status=TaskStatus.IN_PROGRESS
    )

    response = client.get(
        "/api/v1/tasks?filter[status]=in_progress",
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    for task in data["data"]:
        assert task["attributes"]["status"] == "in_progress"


def test_filter_by_assigned_to_me(
    client: TestClient, db: Session, manager_user, admin_user, manager_token: str
):
    """Test filtering tasks assigned to current user."""
    # Create task assigned to manager
    task_service.create_task(
        db, admin_user, "Assigned Task", assigned_to_id=manager_user.id
    )

    # Create unassigned task
    task_service.create_task(db, manager_user, "My Task")

    response = client.get(
        "/api/v1/tasks?filter[assigned_to]=me",
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    for task in data["data"]:
        if task["relationships"]["assigned_to"]["data"]:
            assert (
                int(task["relationships"]["assigned_to"]["data"]["id"])
                == manager_user.id
            )


def test_filter_by_search(
    client: TestClient, db: Session, manager_user, manager_token: str
):
    """Test searching tasks by title/description."""
    task_service.create_task(db, manager_user, "Bug in authentication")
    task_service.create_task(db, manager_user, "Feature request")

    response = client.get(
        "/api/v1/tasks?filter[search]=bug",
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) >= 1
    assert any("bug" in t["attributes"]["title"].lower() for t in data["data"])


# ============================================================================
# Pagination Tests
# ============================================================================


def test_pagination(client: TestClient, db: Session, manager_user, manager_token: str):
    """Test pagination with page number and size."""
    # Create multiple tasks
    for i in range(25):
        task_service.create_task(db, manager_user, f"Task {i}")

    # Get first page
    response = client.get(
        "/api/v1/tasks?page[number]=1&page[size]=10",
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["data"]) == 10
    assert data["meta"]["page"]["number"] == 1
    assert data["meta"]["page"]["size"] == 10
    assert data["meta"]["total"] >= 25


def test_pagination_links(
    client: TestClient, db: Session, manager_user, manager_token: str
):
    """Test pagination links are correct."""
    for i in range(25):
        task_service.create_task(db, manager_user, f"Task {i}")

    response = client.get(
        "/api/v1/tasks?page[number]=2&page[size]=10",
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    assert "links" in data
    assert "self" in data["links"]
    assert "first" in data["links"]
    assert "last" in data["links"]
    assert "prev" in data["links"]
    assert "next" in data["links"]


# ============================================================================
# Sorting Tests
# ============================================================================


def test_sort_by_created_at_desc(
    client: TestClient, db: Session, manager_user, manager_token: str
):
    """Test sorting by created_at descending (newest first)."""
    task1 = task_service.create_task(db, manager_user, "First")
    task2 = task_service.create_task(db, manager_user, "Second")

    response = client.get(
        "/api/v1/tasks?sort=-created_at",
        headers={"Authorization": f"Bearer {manager_token}"},
    )

    assert response.status_code == 200
    data = response.json()
    # Newest should be first
    assert int(data["data"][0]["id"]) == task2.id


# ============================================================================
# Slug Generation Tests
# ============================================================================


def test_slug_generation(db: Session):
    """Test slug is generated from title."""
    slug = generate_slug("Fix Bug in Auth System", db)
    assert slug == "fix-bug-in-auth-system"


def test_slug_collision_handling(db: Session, manager_user):
    """Test slug collision adds counter."""
    task1 = task_service.create_task(db, manager_user, "Test Task")
    task2 = task_service.create_task(db, manager_user, "Test Task")

    assert task1.slug == "test-task"
    assert task2.slug == "test-task-2"


# ============================================================================
# JSON:API Compliance Tests
# ============================================================================


def test_jsonapi_response_structure(
    client: TestClient, db: Session, manager_user, manager_token: str
):
    """Test response follows JSON:API v1.1 spec."""
    task = task_service.create_task(db, manager_user, "Test Task")

    response = client.get(
        f"/api/v1/tasks/{task.id}", headers={"Authorization": f"Bearer {manager_token}"}
    )

    data = response.json()
    assert "data" in data
    assert data["data"]["type"] == "tasks"
    assert "id" in data["data"]
    assert "attributes" in data["data"]
    assert "relationships" in data["data"]
    assert "links" in data["data"]


def test_jsonapi_list_response_structure(client: TestClient, manager_token: str):
    """Test list response follows JSON:API spec."""
    response = client.get(
        "/api/v1/tasks", headers={"Authorization": f"Bearer {manager_token}"}
    )

    data = response.json()
    assert "data" in data
    assert isinstance(data["data"], list)
    assert "meta" in data
    assert "links" in data
    assert "jsonapi" in data
    assert data["jsonapi"]["version"] == "1.1"
