# User Guide - Task Management System

**For**: End Users (Non-Technical)
**Version**: 1.0
**Last Updated**: 2025-10-22

---

## Welcome!

This guide will help you get started with the Task Management System. Whether you're a team member receiving tasks, a manager assigning work, or an administrator managing the system, this guide has you covered.

---

## Getting Started

### What You'll Need

1. **Email address** (provided by your administrator)
2. **Password** (set during registration or provided by admin)
3. **Internet connection**
4. **Web browser** or API client

### Your First Login

1. Navigate to the system URL (provided by your admin)
2. Use the login endpoint: `POST /api/v1/auth/login`
3. Enter your email and password
4. Receive an access token (valid for 1 hour)
5. Use this token for all subsequent requests

**Example Login** (using curl):
```bash
curl -X POST https://tasks.yourcompany.com/api/v1/auth/login \
  -d "username=yourname@company.com&password=YourPassword123!"
```

**Response**:
```json
{
  "access_token": "eyJhbGc...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

---

## Understanding Roles

### Member (Team Member)

**What you can do**:
- View tasks assigned to you
- Update status of your tasks (todo → in_progress → done)
- View task details

**What you cannot do**:
- Create new tasks
- Assign tasks to others
- Delete tasks
- See tasks not assigned to you

### Manager

**What you can do**:
- Everything a Member can do, PLUS:
- Create new tasks
- Assign tasks to team members
- View tasks you created
- View tasks assigned to you
- Delete tasks you created

**What you cannot do**:
- Manage users or roles (admin only)
- View all tasks in the system (unless assigned or created by you)

### Administrator

**What you can do**:
- Everything a Manager can do, PLUS:
- View all tasks in the system
- Manage user accounts
- Assign roles to users
- Delete any task

---

## Common Tasks

### For Team Members

#### 1. View Your Tasks

```bash
# Get all your assigned tasks
curl "https://tasks.yourcompany.com/api/v1/tasks?filter[assigned_to]=me" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

**Response**: List of tasks assigned to you with details.

#### 2. View Task Details

```bash
# Get specific task by ID
curl "https://tasks.yourcompany.com/api/v1/tasks/123" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### 3. Update Task Status

```bash
# Mark task as in progress
curl -X PATCH "https://tasks.yourcompany.com/api/v1/tasks/123" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "in_progress"}'

# Mark task as done
curl -X PATCH "https://tasks.yourcompany.com/api/v1/tasks/123" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "done"}'
```

**Available statuses**:
- `todo` - Not started
- `in_progress` - Working on it
- `done` - Completed
- `cancelled` - Cancelled

---

### For Managers

#### 1. Create a Task

```bash
curl -X POST "https://tasks.yourcompany.com/api/v1/tasks" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Implement new feature",
    "description": "Add user profile page to the application"
  }'
```

#### 2. Create and Assign Task

```bash
curl -X POST "https://tasks.yourcompany.com/api/v1/tasks" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Fix bug in login",
    "description": "Users cant login with special characters",
    "assigned_to_id": 5
  }'
```

**Note**: `assigned_to_id` is the user ID of the team member.

#### 3. Assign Existing Task

```bash
# Assign task to user ID 5
curl -X PATCH "https://tasks.yourcompany.com/api/v1/tasks/123/relationships/assigned-to" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "data": {"type": "users", "id": "5"}
  }'
```

#### 4. Reassign Task

```bash
# Change assignment to user ID 7
curl -X PATCH "https://tasks.yourcompany.com/api/v1/tasks/123/relationships/assigned-to" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "data": {"type": "users", "id": "7"}
  }'
```

#### 5. Unassign Task

```bash
curl -X PATCH "https://tasks.yourcompany.com/api/v1/tasks/123/relationships/assigned-to" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "data": null
  }'
```

#### 6. View Your Team's Tasks

```bash
# View all tasks you created
curl "https://tasks.yourcompany.com/api/v1/tasks" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

As a manager, you'll see:
- Tasks you created
- Tasks assigned to you

#### 7. Filter Tasks

```bash
# Only in-progress tasks
curl "https://tasks.yourcompany.com/api/v1/tasks?filter[status]=in_progress" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Search for tasks
curl "https://tasks.yourcompany.com/api/v1/tasks?filter[search]=bug" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

### For Administrators

#### 1. View All Tasks

```bash
# Admins see ALL tasks in the system
curl "https://tasks.yourcompany.com/api/v1/tasks" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### 2. List All Users

```bash
curl "https://tasks.yourcompany.com/api/v1/users?page[number]=1&page[size]=20" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### 3. View User Details

```bash
curl "https://tasks.yourcompany.com/api/v1/users/5" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### 4. Assign Role to User

```bash
# Assign Manager role (role_id=2) to user
curl -X POST "https://tasks.yourcompany.com/api/v1/users/5/roles" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "role_ids": [2]
  }'
```

**Role IDs**:
- 1 = Admin
- 2 = Manager
- 3 = Member

#### 5. List All Roles

```bash
curl "https://tasks.yourcompany.com/api/v1/roles" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

#### 6. Delete Any Task

```bash
# Admins can delete any task
curl -X DELETE "https://tasks.yourcompany.com/api/v1/tasks/123" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## Understanding Task Visibility

### Who Sees What?

**Members** (no create_tasks permission):
- ✅ Tasks assigned to them
- ❌ Tasks assigned to others
- ❌ Unassigned tasks

**Managers** (with create_tasks permission):
- ✅ Tasks they created
- ✅ Tasks assigned to them
- ❌ Tasks created by other managers (unless assigned to them)

**Admins** (with view_all_tasks permission):
- ✅ All tasks in the system

### Example Scenario

**Setup**:
- Manager Alice creates Task A, assigns to Bob
- Manager Alice creates Task B, unassigned
- Manager Charlie creates Task C, assigns to Bob
- Manager Charlie creates Task D, assigns to Alice

**What Bob (Member) sees**:
- Task A (assigned to him)
- Task C (assigned to him)
- Total: 2 tasks

**What Alice (Manager) sees**:
- Task A (she created)
- Task B (she created)
- Task D (assigned to her)
- Total: 3 tasks

**What Charlie (Manager) sees**:
- Task C (he created)
- Task D (he created)
- Total: 2 tasks

**What Admin sees**:
- All 4 tasks

---

## Workflow Examples

### Complete Task Lifecycle

**Scenario**: Manager assigns task to team member who completes it.

```bash
# 1. Manager creates task
TASK_ID=$(curl -X POST "https://api/tasks" \
  -H "Authorization: Bearer $MANAGER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "Write documentation", "description": "User guide"}' \
  | jq -r '.data.id')

# 2. Manager assigns to team member (user_id=10)
curl -X PATCH "https://api/tasks/$TASK_ID/relationships/assigned-to" \
  -H "Authorization: Bearer $MANAGER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"data": {"type": "users", "id": "10"}}'

# 3. Team member views assigned tasks
curl "https://api/tasks?filter[assigned_to]=me" \
  -H "Authorization: Bearer $MEMBER_TOKEN"

# 4. Team member starts work
curl -X PATCH "https://api/tasks/$TASK_ID" \
  -H "Authorization: Bearer $MEMBER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "in_progress"}'

# 5. Team member completes task
curl -X PATCH "https://api/tasks/$TASK_ID" \
  -H "Authorization: Bearer $MEMBER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "done"}'

# 6. Manager verifies completion
curl "https://api/tasks/$TASK_ID" \
  -H "Authorization: Bearer $MANAGER_TOKEN"
```

---

## Tips & Best Practices

### For All Users

1. **Keep your token secure** - Don't share it or commit it to code
2. **Tokens expire in 1 hour** - Re-authenticate when expired
3. **Use descriptive task titles** - Makes searching easier
4. **Update task status regularly** - Keeps everyone informed

### For Managers

1. **Assign tasks clearly** - Include detailed descriptions
2. **Review tasks regularly** - Check team progress
3. **Reassign if needed** - Workload balancing is important
4. **Don't delete tasks unnecessarily** - They contain valuable history

### For Administrators

1. **Be careful with user roles** - Admin access is powerful
2. **Don't delete the default roles** - System relies on them
3. **Audit user access regularly** - Remove inactive users
4. **Backup before major changes** - Safety first

---

## Frequently Asked Questions

### Q: How long does my login token last?

**A**: 1 hour. After that, you'll need to login again.

### Q: Can I change my password?

**A**: Yes, use the user update endpoint (currently admin-only, or contact your admin).

### Q: Why can't I see a task my colleague mentioned?

**A**: You may not have permission. Tasks are only visible based on your role:
- Members see only assigned tasks
- Managers see created + assigned tasks
- Admins see all tasks

### Q: Can I assign a task to multiple people?

**A**: Not currently. Each task can be assigned to one person at a time. Create separate tasks for multiple assignees.

### Q: What happens if I delete a task by mistake?

**A**: Deleted tasks are permanently removed. Contact your administrator if you need to recover a task from backup.

### Q: Can I see who created a task?

**A**: Yes, task responses include the creator information in relationships.

### Q: How do I search for tasks?

**A**: Use the search filter: `?filter[search]=keyword`

---

## Getting Help

### Technical Issues

- Check the API documentation: `/docs` endpoint
- Contact your system administrator
- Review the error message in the API response

### Account Issues

- Contact your administrator for:
  - Password resets
  - Role changes
  - Account access

### Feature Requests

- Submit feature requests to your administrator or project manager

---

## Quick Reference

### Common Endpoints

| Action | Method | Endpoint |
|--------|--------|----------|
| Login | POST | `/api/v1/auth/login` |
| My Profile | GET | `/api/v1/auth/me` |
| List Tasks | GET | `/api/v1/tasks` |
| Get Task | GET | `/api/v1/tasks/{id}` |
| Create Task | POST | `/api/v1/tasks` |
| Update Task | PATCH | `/api/v1/tasks/{id}` |
| Delete Task | DELETE | `/api/v1/tasks/{id}` |
| Assign Task | PATCH | `/api/v1/tasks/{id}/relationships/assigned-to` |

### Task Statuses

- `todo` - Not started (default)
- `in_progress` - Being worked on
- `done` - Completed
- `cancelled` - Cancelled

### Roles

- **Member**: View and update assigned tasks
- **Manager**: Create, assign, and manage tasks
- **Admin**: Full system access

---

**Need More Help?** Contact your system administrator or refer to the complete API documentation.
