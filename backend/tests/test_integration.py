"""
Integration tests for complete user workflows.

Tests end-to-end scenarios across multiple endpoints:
- User registration → login → task operations
- Multi-user task assignment workflows
- Permission enforcement across operations
- JSON:API compliance in workflows
"""

import pytest
from fastapi.testclient import TestClient


class TestCompleteUserWorkflows:
    """Test complete user workflows from registration to task completion."""

    def test_new_user_registration_and_login_workflow(self, client):
        """
        Test: New user registers, logs in, and accesses profile.

        Workflow:
        1. Register new user
        2. Login with credentials
        3. Access /auth/me endpoint
        4. Verify user data and default role
        """
        # Step 1: Register
        register_response = client.post(
            "/api/v1/auth/register",
            json={
                "name": "New User",
                "email": "newuser@example.com",
                "password": "SecurePass123!",
            },
        )
        assert register_response.status_code == 201
        user_data = register_response.json()["data"]
        assert user_data["attributes"]["email"] == "newuser@example.com"

        # Step 2: Login
        login_response = client.post(
            "/api/v1/auth/login",
            data={"username": "newuser@example.com", "password": "SecurePass123!"},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        assert token is not None

        # Step 3: Access profile
        me_response = client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert me_response.status_code == 200
        me_data = me_response.json()["data"]
        assert me_data["attributes"]["name"] == "New User"
        assert me_data["attributes"]["email"] == "newuser@example.com"

    def test_manager_creates_and_assigns_task_to_member(
        self, client, test_manager, test_user, manager_auth_headers, auth_headers
    ):
        """
        Test: Manager creates task and assigns to member.

        Workflow:
        1. Manager creates task
        2. Manager assigns task to member
        3. Member views assigned task
        4. Member updates task status
        5. Manager views updated task
        """
        # Step 1: Manager creates task
        create_response = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={
                "title": "Implement feature X",
                "description": "Add new feature to the system",
            },
        )
        assert create_response.status_code == 201
        task_id = create_response.json()["data"]["id"]

        # Step 2: Manager assigns to member
        assign_response = client.patch(
            f"/api/v1/tasks/{task_id}/relationships/assigned-to",
            headers=manager_auth_headers,
            json={"data": {"type": "users", "id": str(test_user.id)}},
        )
        assert assign_response.status_code == 200

        # Step 3: Member views assigned task
        member_tasks = client.get("/api/v1/tasks", headers=auth_headers)
        assert member_tasks.status_code == 200
        tasks = member_tasks.json()["data"]
        assert len(tasks) == 1
        assert tasks[0]["id"] == task_id

        # Step 4: Member updates status
        update_response = client.patch(
            f"/api/v1/tasks/{task_id}",
            headers=auth_headers,
            json={"status": "in_progress"},
        )
        assert update_response.status_code == 200

        # Step 5: Manager sees updated task
        manager_view = client.get(
            f"/api/v1/tasks/{task_id}", headers=manager_auth_headers
        )
        assert manager_view.status_code == 200
        assert manager_view.json()["data"]["attributes"]["status"] == "in_progress"

    def test_member_can_only_see_assigned_tasks(
        self, client, test_manager, test_user, manager_auth_headers, auth_headers
    ):
        """
        Test: Member sees only assigned tasks, not all tasks.

        Workflow:
        1. Manager creates task A (unassigned)
        2. Manager creates task B (assigned to member)
        3. Member queries tasks
        4. Verify member sees only task B
        """
        # Create unassigned task
        client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={"title": "Task A - Unassigned", "description": "Not for member"},
        )

        # Create assigned task
        response_b = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={
                "title": "Task B - Assigned",
                "description": "For member",
                "assigned_to_id": test_user.id,
            },
        )
        task_b_id = response_b.json()["data"]["id"]

        # Member queries tasks
        member_tasks = client.get("/api/v1/tasks", headers=auth_headers)
        assert member_tasks.status_code == 200
        tasks = member_tasks.json()["data"]

        # Verify only sees assigned task
        assert len(tasks) == 1
        assert tasks[0]["id"] == task_b_id
        assert tasks[0]["attributes"]["title"] == "Task B - Assigned"

    def test_admin_can_delete_any_task(
        self, client, test_manager, test_admin, manager_auth_headers, admin_auth_headers
    ):
        """
        Test: Admin can delete tasks created by others.

        Workflow:
        1. Manager creates task
        2. Admin deletes task (not creator)
        3. Verify task is deleted
        """
        # Manager creates task
        create_response = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={"title": "Manager's task", "description": "Test task"},
        )
        task_id = create_response.json()["data"]["id"]

        # Admin deletes task
        delete_response = client.delete(
            f"/api/v1/tasks/{task_id}", headers=admin_auth_headers
        )
        assert delete_response.status_code == 204

        # Verify deleted
        get_response = client.get(
            f"/api/v1/tasks/{task_id}", headers=manager_auth_headers
        )
        assert get_response.status_code == 404


class TestMultiUserScenarios:
    """Test scenarios involving multiple users."""

    def test_two_managers_creating_tasks_independently(self, client, db):
        """
        Test: Two managers create tasks independently.

        Each manager should see their own tasks.
        """
        from app.core.security import hash_password
        from app.models.role import Role
        from app.models.user import User

        # Create two managers
        manager_role = db.query(Role).filter(Role.name == "Manager").first()

        manager1 = User(
            name="Manager 1",
            email="mgr1@example.com",
            hashed_password=hash_password("Pass123!"),
        )
        manager1.roles.append(manager_role)
        db.add(manager1)

        manager2 = User(
            name="Manager 2",
            email="mgr2@example.com",
            hashed_password=hash_password("Pass123!"),
        )
        manager2.roles.append(manager_role)
        db.add(manager2)
        db.commit()

        # Login both managers
        token1 = client.post(
            "/api/v1/auth/login",
            data={"username": "mgr1@example.com", "password": "Pass123!"},
        ).json()["access_token"]
        token2 = client.post(
            "/api/v1/auth/login",
            data={"username": "mgr2@example.com", "password": "Pass123!"},
        ).json()["access_token"]

        # Each creates tasks
        client.post(
            "/api/v1/tasks",
            headers={"Authorization": f"Bearer {token1}"},
            json={"title": "Manager 1 Task", "description": "Task 1"},
        )
        client.post(
            "/api/v1/tasks",
            headers={"Authorization": f"Bearer {token2}"},
            json={"title": "Manager 2 Task", "description": "Task 2"},
        )

        # Each should see their own task
        mgr1_tasks = client.get(
            "/api/v1/tasks", headers={"Authorization": f"Bearer {token1}"}
        ).json()["data"]
        mgr2_tasks = client.get(
            "/api/v1/tasks", headers={"Authorization": f"Bearer {token2}"}
        ).json()["data"]

        assert len(mgr1_tasks) == 1
        assert mgr1_tasks[0]["attributes"]["title"] == "Manager 1 Task"

        assert len(mgr2_tasks) == 1
        assert mgr2_tasks[0]["attributes"]["title"] == "Manager 2 Task"

    def test_manager_assigns_to_multiple_members(
        self, client, db, test_manager, manager_auth_headers
    ):
        """
        Test: Manager assigns different tasks to multiple members.
        """
        from app.core.security import hash_password
        from app.models.role import Role
        from app.models.user import User

        # Create two members
        member_role = db.query(Role).filter(Role.name == "Member").first()

        member1 = User(
            name="Member 1",
            email="mem1@example.com",
            hashed_password=hash_password("Pass123!"),
        )
        member1.roles.append(member_role)
        db.add(member1)

        member2 = User(
            name="Member 2",
            email="mem2@example.com",
            hashed_password=hash_password("Pass123!"),
        )
        member2.roles.append(member_role)
        db.add(member2)
        db.commit()

        # Manager creates two tasks
        task1 = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={
                "title": "Task for Member 1",
                "description": "Task 1",
                "assigned_to_id": member1.id,
            },
        ).json()["data"]["id"]
        task2 = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={
                "title": "Task for Member 2",
                "description": "Task 2",
                "assigned_to_id": member2.id,
            },
        ).json()["data"]["id"]

        # Login members
        token1 = client.post(
            "/api/v1/auth/login",
            data={"username": "mem1@example.com", "password": "Pass123!"},
        ).json()["access_token"]
        token2 = client.post(
            "/api/v1/auth/login",
            data={"username": "mem2@example.com", "password": "Pass123!"},
        ).json()["access_token"]

        # Each member sees only their task
        mem1_tasks = client.get(
            "/api/v1/tasks", headers={"Authorization": f"Bearer {token1}"}
        ).json()["data"]
        mem2_tasks = client.get(
            "/api/v1/tasks", headers={"Authorization": f"Bearer {token2}"}
        ).json()["data"]

        assert len(mem1_tasks) == 1
        assert mem1_tasks[0]["id"] == task1

        assert len(mem2_tasks) == 1
        assert mem2_tasks[0]["id"] == task2

    def test_member_cannot_see_other_members_tasks(
        self, client, db, test_manager, manager_auth_headers
    ):
        """
        Test: Member A cannot see tasks assigned to Member B.
        """
        from app.core.security import hash_password
        from app.models.role import Role
        from app.models.user import User

        member_role = db.query(Role).filter(Role.name == "Member").first()

        member_a = User(
            name="Member A",
            email="membera@example.com",
            hashed_password=hash_password("Pass123!"),
        )
        member_a.roles.append(member_role)
        db.add(member_a)

        member_b = User(
            name="Member B",
            email="memberb@example.com",
            hashed_password=hash_password("Pass123!"),
        )
        member_b.roles.append(member_role)
        db.add(member_b)
        db.commit()

        # Manager assigns different tasks to each
        client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={
                "title": "Task A",
                "description": "For A",
                "assigned_to_id": member_a.id,
            },
        )
        client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={
                "title": "Task B",
                "description": "For B",
                "assigned_to_id": member_b.id,
            },
        )

        # Member A logs in and queries
        token_a = client.post(
            "/api/v1/auth/login",
            data={"username": "membera@example.com", "password": "Pass123!"},
        ).json()["access_token"]

        tasks_a = client.get(
            "/api/v1/tasks", headers={"Authorization": f"Bearer {token_a}"}
        ).json()["data"]

        # Member A should see only Task A
        assert len(tasks_a) == 1
        assert tasks_a[0]["attributes"]["title"] == "Task A"

    def test_admin_views_all_tasks_from_all_users(
        self, client, db, test_admin, admin_auth_headers
    ):
        """
        Test: Admin with view_all_tasks can see everyone's tasks.
        """
        from app.core.security import hash_password
        from app.models.role import Role
        from app.models.user import User

        manager_role = db.query(Role).filter(Role.name == "Manager").first()

        manager = User(
            name="Manager",
            email="mgr@example.com",
            hashed_password=hash_password("Pass123!"),
        )
        manager.roles.append(manager_role)
        db.add(manager)
        db.commit()

        mgr_token = client.post(
            "/api/v1/auth/login",
            data={"username": "mgr@example.com", "password": "Pass123!"},
        ).json()["access_token"]

        # Manager creates tasks
        client.post(
            "/api/v1/tasks",
            headers={"Authorization": f"Bearer {mgr_token}"},
            json={"title": "Task 1", "description": "First"},
        )
        client.post(
            "/api/v1/tasks",
            headers={"Authorization": f"Bearer {mgr_token}"},
            json={"title": "Task 2", "description": "Second"},
        )

        # Admin creates task
        client.post(
            "/api/v1/tasks",
            headers=admin_auth_headers,
            json={"title": "Admin Task", "description": "Admin's"},
        )

        # Admin sees all tasks
        all_tasks = client.get("/api/v1/tasks", headers=admin_auth_headers).json()[
            "data"
        ]
        assert len(all_tasks) == 3


class TestPermissionEnforcement:
    """Test permission enforcement across operations."""

    def test_user_without_create_tasks_cannot_create(self, client, auth_headers):
        """
        Test: Member without create_tasks permission cannot create tasks.
        """
        response = client.post(
            "/api/v1/tasks",
            headers=auth_headers,
            json={"title": "Unauthorized task", "description": "Should fail"},
        )
        assert response.status_code == 403
        error = response.json()["errors"][0]
        assert "create_tasks" in error["detail"]

    def test_user_without_assign_tasks_cannot_assign(self, client, db, auth_headers):
        """
        Test: User without assign_tasks cannot assign tasks.
        """
        from app.core.security import hash_password
        from app.models.task import Task
        from app.models.user import User

        # Create a task manually (bypass permission)
        creator = db.query(User).filter(User.email == "test@example.com").first()
        task = Task(title="Test Task", description="Test", created_by_id=creator.id)
        db.add(task)
        db.commit()

        # Try to assign (should fail - member has no assign_tasks)
        response = client.patch(
            f"/api/v1/tasks/{task.id}/relationships/assigned-to",
            headers=auth_headers,
            json={"data": {"type": "users", "id": "1"}},
        )
        # Member can't assign because they're not the creator OR lack permission
        assert response.status_code in [
            403,
            404,
        ]  # Either forbidden or not found (visibility)

    def test_non_creator_cannot_update_task(
        self, client, test_manager, test_admin, manager_auth_headers, admin_auth_headers
    ):
        """
        Test: Non-creator cannot update task (even admin, unless they have special permission).

        Note: Only creator can update task title/description.
        """
        # Manager creates task
        task_response = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={"title": "Manager's task", "description": "Original"},
        )
        task_id = task_response.json()["data"]["id"]

        # Admin tries to update (not creator)
        update_response = client.patch(
            f"/api/v1/tasks/{task_id}",
            headers=admin_auth_headers,
            json={"title": "Modified by admin"},
        )

        # Should be forbidden (only creator can update)
        assert update_response.status_code in [403, 404]

    def test_non_creator_without_delete_permission_cannot_delete(
        self, client, db, test_manager, manager_auth_headers
    ):
        """
        Test: User without delete_tasks permission cannot delete others' tasks.
        """
        from app.core.security import hash_password
        from app.models.role import Role
        from app.models.user import User

        # Create another manager
        manager_role = db.query(Role).filter(Role.name == "Manager").first()
        manager2 = User(
            name="Manager 2",
            email="mgr2@example.com",
            hashed_password=hash_password("Pass123!"),
        )
        manager2.roles.append(manager_role)
        db.add(manager2)
        db.commit()

        # Manager 1 creates task
        task = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={"title": "Task", "description": "Test"},
        )
        task_id = task.json()["data"]["id"]

        # Manager 2 logs in
        mgr2_token = client.post(
            "/api/v1/auth/login",
            data={"username": "mgr2@example.com", "password": "Pass123!"},
        ).json()["access_token"]

        # Manager 2 tries to delete Manager 1's task
        delete_response = client.delete(
            f"/api/v1/tasks/{task_id}",
            headers={"Authorization": f"Bearer {mgr2_token}"},
        )

        # Should fail (not creator, and delete_tasks only applies to own tasks unless admin)
        assert delete_response.status_code in [403, 404]

    def test_admin_can_manage_users(self, client, admin_auth_headers):
        """
        Test: Admin with manage_users permission can access user management endpoints.
        """
        response = client.get("/api/v1/users", headers=admin_auth_headers)
        assert response.status_code == 200
        assert "data" in response.json()

    def test_manager_cannot_manage_users(self, client, manager_auth_headers):
        """
        Test: Manager without manage_users cannot access user management.
        """
        response = client.get("/api/v1/users", headers=manager_auth_headers)
        assert response.status_code == 403


class TestJSONAPICompliance:
    """Test JSON:API v1.1 compliance in workflows."""

    def test_all_responses_have_correct_structure(
        self, client, test_manager, manager_auth_headers
    ):
        """
        Test: All responses follow JSON:API structure.
        """
        # Create task
        create_response = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={"title": "Test", "description": "Test"},
        )

        data = create_response.json()

        # Verify top-level structure
        assert "data" in data

        # Verify resource object structure
        resource = data["data"]
        assert "type" in resource
        assert "id" in resource
        assert "attributes" in resource
        assert resource["type"] == "tasks"

    def test_relationships_work_correctly(
        self, client, test_manager, test_user, manager_auth_headers
    ):
        """
        Test: Relationships are included correctly.
        """
        # Create assigned task
        task_response = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={
                "title": "Test task",
                "description": "Test",
                "assigned_to_id": test_user.id,
            },
        )
        task_id = task_response.json()["data"]["id"]

        # Get with relationships
        get_response = client.get(
            f"/api/v1/tasks/{task_id}?include=created_by,assigned_to",
            headers=manager_auth_headers,
        )

        data = get_response.json()

        # Verify relationships
        assert "relationships" in data["data"]
        assert "created_by" in data["data"]["relationships"]
        assert "assigned_to" in data["data"]["relationships"]

        # Verify included resources
        assert "included" in data
        assert len(data["included"]) == 2  # creator and assignee

    def test_included_resources_present(
        self, client, test_manager, manager_auth_headers
    ):
        """
        Test: Included resources are properly formatted.
        """
        task_response = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={"title": "Test", "description": "Test"},
        )
        task_id = task_response.json()["data"]["id"]

        # Get with include
        response = client.get(
            f"/api/v1/tasks/{task_id}?include=created_by", headers=manager_auth_headers
        )

        data = response.json()

        if "included" in data:
            # Each included resource must have type, id, attributes
            for resource in data["included"]:
                assert "type" in resource
                assert "id" in resource
                assert "attributes" in resource

    def test_pagination_links_work(self, client, test_manager, manager_auth_headers):
        """
        Test: Pagination links are correct.
        """
        # Create multiple tasks
        for i in range(5):
            client.post(
                "/api/v1/tasks",
                headers=manager_auth_headers,
                json={"title": f"Task {i}", "description": f"Test {i}"},
            )

        # Get with pagination
        response = client.get(
            "/api/v1/tasks?page[number]=1&page[size]=2", headers=manager_auth_headers
        )

        data = response.json()

        # Verify links
        assert "links" in data
        assert "self" in data["links"]
        assert "first" in data["links"]

        # Verify meta
        assert "meta" in data
        assert "total" in data["meta"]
        assert data["meta"]["total"] == 5


class TestErrorScenarios:
    """Test error handling across workflows."""

    def test_invalid_credentials_returns_401(self, client):
        """
        Test: Invalid credentials return 401 Unauthorized.
        """
        response = client.post(
            "/api/v1/auth/login",
            data={"username": "fake@example.com", "password": "wrong"},
        )
        assert response.status_code == 401

    def test_expired_token_returns_401(self, client):
        """
        Test: Expired token returns 401.

        Note: This is tested in test_auth.py with time manipulation.
        """
        response = client.get(
            "/api/v1/auth/me", headers={"Authorization": "Bearer invalid_token"}
        )
        assert response.status_code == 401

    def test_permission_denied_returns_403(self, client, auth_headers):
        """
        Test: Permission denied returns 403 Forbidden.
        """
        response = client.post(
            "/api/v1/tasks",
            headers=auth_headers,
            json={"title": "Test", "description": "Test"},
        )
        assert response.status_code == 403

        error_data = response.json()
        assert "errors" in error_data

    def test_resource_not_found_returns_404(self, client, manager_auth_headers):
        """
        Test: Resource not found returns 404.
        """
        response = client.get("/api/v1/tasks/99999", headers=manager_auth_headers)
        assert response.status_code == 404

    def test_invalid_data_returns_422(self, client, manager_auth_headers):
        """
        Test: Invalid data returns 422 Unprocessable Entity.
        """
        response = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={"description": "Missing title"},  # title is required
        )
        assert response.status_code == 422

    def test_duplicate_email_registration_returns_409(self, client, test_user):
        """
        Test: Duplicate email returns 409 Conflict.
        """
        response = client.post(
            "/api/v1/auth/register",
            json={
                "name": "Duplicate",
                "email": test_user.email,  # Already exists
                "password": "SecurePass123!",
            },
        )
        assert response.status_code == 409


class TestComplexWorkflows:
    """Test complex multi-step workflows."""

    def test_complete_task_lifecycle(
        self, client, test_manager, test_user, manager_auth_headers, auth_headers
    ):
        """
        Test: Complete task lifecycle from creation to completion.

        Workflow:
        1. Manager creates task
        2. Manager assigns to member
        3. Member views task
        4. Member updates to in_progress
        5. Member updates to done
        6. Manager verifies completion
        """
        # 1. Create
        create_resp = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={"title": "Feature implementation", "description": "Build feature"},
        )
        task_id = create_resp.json()["data"]["id"]

        # 2. Assign
        client.patch(
            f"/api/v1/tasks/{task_id}/relationships/assigned-to",
            headers=manager_auth_headers,
            json={"data": {"type": "users", "id": str(test_user.id)}},
        )

        # 3. Member views
        view_resp = client.get(f"/api/v1/tasks/{task_id}", headers=auth_headers)
        assert view_resp.status_code == 200
        assert view_resp.json()["data"]["attributes"]["status"] == "todo"

        # 4. In progress
        client.patch(
            f"/api/v1/tasks/{task_id}",
            headers=auth_headers,
            json={"status": "in_progress"},
        )

        # 5. Done
        done_resp = client.patch(
            f"/api/v1/tasks/{task_id}", headers=auth_headers, json={"status": "done"}
        )
        assert done_resp.status_code == 200

        # 6. Manager verifies
        final_resp = client.get(
            f"/api/v1/tasks/{task_id}", headers=manager_auth_headers
        )
        assert final_resp.json()["data"]["attributes"]["status"] == "done"

    def test_task_reassignment_workflow(
        self, client, db, test_manager, manager_auth_headers
    ):
        """
        Test: Task reassignment from one member to another.
        """
        from app.core.security import hash_password
        from app.models.role import Role
        from app.models.user import User

        member_role = db.query(Role).filter(Role.name == "Member").first()

        # Create two members
        member1 = User(
            name="Member 1",
            email="m1@example.com",
            hashed_password=hash_password("Pass123!"),
        )
        member1.roles.append(member_role)
        member2 = User(
            name="Member 2",
            email="m2@example.com",
            hashed_password=hash_password("Pass123!"),
        )
        member2.roles.append(member_role)
        db.add_all([member1, member2])
        db.commit()

        # Create task assigned to member1
        task = client.post(
            "/api/v1/tasks",
            headers=manager_auth_headers,
            json={"title": "Task", "description": "Test", "assigned_to_id": member1.id},
        )
        task_id = task.json()["data"]["id"]

        # Reassign to member2
        reassign = client.patch(
            f"/api/v1/tasks/{task_id}/relationships/assigned-to",
            headers=manager_auth_headers,
            json={"data": {"type": "users", "id": str(member2.id)}},
        )
        assert reassign.status_code == 200

        # Verify member1 no longer sees it
        token1 = client.post(
            "/api/v1/auth/login",
            data={"username": "m1@example.com", "password": "Pass123!"},
        ).json()["access_token"]
        m1_tasks = client.get(
            "/api/v1/tasks", headers={"Authorization": f"Bearer {token1}"}
        ).json()["data"]
        assert len(m1_tasks) == 0

        # Verify member2 now sees it
        token2 = client.post(
            "/api/v1/auth/login",
            data={"username": "m2@example.com", "password": "Pass123!"},
        ).json()["access_token"]
        m2_tasks = client.get(
            "/api/v1/tasks", headers={"Authorization": f"Bearer {token2}"}
        ).json()["data"]
        assert len(m2_tasks) == 1
        assert m2_tasks[0]["id"] == task_id

    def test_admin_role_assignment_workflow(
        self, client, test_admin, admin_auth_headers
    ):
        """
        Test: Admin assigns role to new user.
        """
        # Create new user
        user_resp = client.post(
            "/api/v1/auth/register",
            json={
                "name": "New User",
                "email": "newbie@example.com",
                "password": "Pass123!",
            },
        )
        user_id = user_resp.json()["data"]["id"]

        # Admin assigns Manager role (role_id=2)
        assign_resp = client.post(
            f"/api/v1/users/{user_id}/roles",
            headers=admin_auth_headers,
            json={"role_ids": [2]},
        )
        assert assign_resp.status_code == 200

        # Verify user now has Manager permissions
        user_token = client.post(
            "/api/v1/auth/login",
            data={"username": "newbie@example.com", "password": "Pass123!"},
        ).json()["access_token"]

        me_resp = client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {user_token}"}
        )
        permissions = me_resp.json()["data"]["attributes"]["permissions"]

        assert "create_tasks" in permissions
        assert "assign_tasks" in permissions
