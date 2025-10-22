# FastAPI Task Management System - Project Plan

**Project Manager**: Claude Code (Agile PM Senior)
**Start Date**: 2025-10-21
**Target Completion**: TBD (based on architecture review)

---

## Executive Summary

Building a production-ready FastAPI task management system with role-based access control, following JSON:API specification standards. The system will use MariaDB as the database and implement secure authentication and authorization patterns.

---

## Requirements Analysis

### Functional Requirements

**FR1 - User Management**
- Users have: name, email, password
- User authentication required
- Password must be securely hashed

**FR2 - Task Management**
- Tasks have: title, slug, description, created_by, assigned_to
- Tasks can be created by authorized users
- Tasks can be assigned to other users
- Automatic slug generation from title

**FR3 - Role-Based Access Control**
- System has Roles
- Roles have Permissions
- Users are assigned Roles
- Permissions control task creation ability

**FR4 - Permission-Based Visibility**
- Users with "create_tasks" permission can see:
  - Tasks they created
  - Tasks they assigned to others
- Users without "create_tasks" permission can see:
  - Only tasks assigned to them

**FR5 - JSON:API Compliance**
- All endpoints follow JSON:API specification
- Proper resource objects, relationships, included resources
- Standard error format
- Support for filtering, pagination, sorting

### Non-Functional Requirements

**NFR1 - Security**
- Secure password storage (bcrypt)
- JWT-based authentication
- Role-based authorization
- SQL injection prevention (ORM)
- CORS configuration

**NFR2 - Performance**
- Efficient database queries with proper indexing
- Connection pooling
- Pagination for large datasets

**NFR3 - Maintainability**
- Clean architecture (separation of concerns)
- Comprehensive documentation
- Type hints throughout
- Automated testing

**NFR4 - Database**
- MariaDB database named "Tasks"
- Proper relationships with foreign keys
- Migration system for schema changes

---

## System Architecture

### Proposed Project Structure

```
tasks/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app initialization
│   ├── config.py               # Configuration settings
│   ├── database.py             # Database connection
│   │
│   ├── models/                 # SQLAlchemy models
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── task.py
│   │   ├── role.py
│   │   └── permission.py
│   │
│   ├── schemas/                # Pydantic schemas (JSON:API)
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── task.py
│   │   └── jsonapi.py          # JSON:API base schemas
│   │
│   ├── api/                    # API routes
│   │   ├── __init__.py
│   │   ├── deps.py             # Dependencies (auth, db session)
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── users.py
│   │   │   ├── tasks.py
│   │   │   ├── auth.py
│   │   │   └── roles.py
│   │
│   ├── core/                   # Core functionality
│   │   ├── __init__.py
│   │   ├── security.py         # Password hashing, JWT
│   │   ├── permissions.py      # Permission checking
│   │   └── jsonapi.py          # JSON:API utilities
│   │
│   └── services/               # Business logic
│       ├── __init__.py
│       ├── user_service.py
│       └── task_service.py
│
├── alembic/                    # Database migrations
│   ├── versions/
│   └── env.py
│
├── tests/
│   ├── __init__.py
│   ├── test_auth.py
│   ├── test_tasks.py
│   └── test_permissions.py
│
├── alembic.ini
├── requirements.txt
├── .env.example
├── README.md
├── PROJECT_PLAN.md             # This file
└── PROJECT_PROGRESS.md         # Progress tracking
```

### Database Schema (Preliminary)

**Tables**:
1. `users` - User accounts
2. `tasks` - Tasks
3. `roles` - Role definitions
4. `permissions` - Permission definitions
5. `user_roles` - Many-to-many (User ↔ Role)
6. `role_permissions` - Many-to-many (Role ↔ Permission)

---

## Work Breakdown Structure

### Sprint 0: Architecture & Design (Agent: senior-backend-architect)

**Duration**: 1 session
**Priority**: Critical
**Status**: Pending

**User Stories**:
- As a PM, I need a complete technical architecture design
- As a developer, I need clear database schema with relationships
- As a developer, I need JSON:API implementation guidance
- As a developer, I need security best practices defined

**Tasks**:
1. Review JSON:API specification (https://jsonapi.org/)
2. Design complete database schema with all relationships
3. Define authentication flow (registration, login, token refresh)
4. Define authorization strategy (permission checking)
5. Recommend technology stack and libraries
6. Design API endpoint structure following JSON:API
7. Identify potential security vulnerabilities
8. Create architecture documentation

**Acceptance Criteria**:
- Complete ERD (Entity Relationship Diagram) in documentation
- All API endpoints documented with JSON:API format examples
- Security strategy clearly defined
- Technology recommendations provided with justification

**Deliverables**:
- `ARCHITECTURE.md` document
- Database schema design
- API endpoint specifications
- Technology stack recommendation

---

### Sprint 1: Foundation & Database (Agent: general-purpose)

**Duration**: 1-2 sessions
**Priority**: Critical
**Dependencies**: Sprint 0 complete
**Status**: Pending

**User Stories**:
- As a developer, I need database connection configured
- As a developer, I need all models defined with relationships
- As a developer, I need migration system setup

**Tasks**:
1. Install dependencies (SQLAlchemy, Alembic, PyMySQL/aiomysql, etc.)
2. Configure database connection (config.py, database.py)
3. Create SQLAlchemy models:
   - User model
   - Task model
   - Role model
   - Permission model
   - Association tables (user_roles, role_permissions)
4. Setup Alembic for migrations
5. Create initial migration
6. Create seed data script:
   - Default roles: "Admin", "Task Manager", "Team Member"
   - Default permissions: "create_tasks", "assign_tasks", "view_all_tasks"
   - Admin user with all permissions

**Acceptance Criteria**:
- Database connection successful
- All models properly related with foreign keys
- Migration runs successfully and creates all tables
- Seed data creates default roles and permissions

**Deliverables**:
- All model files in `app/models/`
- Database configuration in `app/database.py`
- Initial Alembic migration
- Seed data script

---

### Sprint 2: Authentication & Security (Agent: senior-backend-architect)

**Duration**: 1-2 sessions
**Priority**: Critical
**Dependencies**: Sprint 1 complete
**Status**: Pending

**User Stories**:
- As a user, I can register a new account
- As a user, I can login with email/password
- As a user, I receive a JWT token upon login
- As a developer, I can protect endpoints with authentication

**Tasks**:
1. Implement password hashing (passlib + bcrypt)
2. Implement JWT token generation/validation (python-jose)
3. Create authentication dependencies (get_current_user)
4. Create registration endpoint (POST /users)
5. Create login endpoint (POST /auth/login)
6. Create "get current user" endpoint (GET /auth/me)
7. Implement error handling for authentication failures

**Acceptance Criteria**:
- Users can register with hashed passwords
- Users can login and receive valid JWT
- Protected endpoints reject invalid/missing tokens
- Token expiration works correctly
- All endpoints follow JSON:API format

**Deliverables**:
- `app/core/security.py` with auth utilities
- `app/api/v1/auth.py` with auth endpoints
- `app/api/deps.py` with authentication dependencies
- Tests for authentication flow

---

### Sprint 3: Authorization & Permissions (Agent: senior-backend-architect)

**Duration**: 1-2 sessions
**Priority**: High
**Dependencies**: Sprint 2 complete
**Status**: Pending

**User Stories**:
- As a developer, I can check if a user has a specific permission
- As an admin, I can assign roles to users
- As a system, I enforce permission-based access control

**Tasks**:
1. Create permission checking utilities
2. Create role assignment endpoints (admin only)
3. Implement permission-based dependencies:
   - `require_permission("create_tasks")`
   - `require_permission("assign_tasks")`
4. Create role management endpoints (CRUD)
5. Implement user-role assignment logic
6. Add authorization tests

**Acceptance Criteria**:
- Permission checking works correctly
- Users with permissions can access protected endpoints
- Users without permissions are denied access
- Proper JSON:API error responses (403 Forbidden)

**Deliverables**:
- `app/core/permissions.py` with permission utilities
- `app/api/v1/roles.py` with role endpoints
- Permission-based dependencies in `app/api/deps.py`

---

### Sprint 4: Task Management API (Agent: general-purpose)

**Duration**: 2 sessions
**Priority**: High
**Dependencies**: Sprint 3 complete
**Status**: Pending

**User Stories**:
- As a user with permission, I can create tasks
- As a user with permission, I can assign tasks to other users
- As a user, I can view tasks based on my permissions
- As a user, I can update and delete my tasks
- As a user, I receive data in JSON:API format

**Tasks**:
1. Implement JSON:API response formatting utilities
2. Create Task CRUD endpoints:
   - POST /tasks (create task, requires permission)
   - GET /tasks (list tasks with filtering)
   - GET /tasks/{id} (get single task)
   - PATCH /tasks/{id} (update task)
   - DELETE /tasks/{id} (delete task)
3. Implement task assignment logic:
   - POST /tasks/{id}/relationships/assigned-to
   - PATCH /tasks/{id}/relationships/assigned-to
4. Implement filtering based on permissions:
   - Can create tasks: show created + assigned tasks
   - Cannot create tasks: show only assigned tasks
5. Implement JSON:API features:
   - Pagination (page[number], page[size])
   - Sorting (sort=created_at,-title)
   - Filtering (filter[created_by]=user_id)
   - Sparse fieldsets
   - Include relationships
6. Generate slug from title automatically

**Acceptance Criteria**:
- All endpoints return JSON:API compliant responses
- Task visibility follows business rules exactly
- Users can only modify tasks they created
- Pagination, sorting, filtering work correctly
- Relationship endpoints work for task assignment

**Deliverables**:
- `app/api/v1/tasks.py` with all task endpoints
- `app/core/jsonapi.py` with JSON:API utilities
- `app/services/task_service.py` with business logic
- `app/schemas/task.py` with Pydantic schemas

---

### Sprint 5: Testing & Documentation (Agent: general-purpose)

**Duration**: 1 session
**Priority**: Medium
**Dependencies**: Sprint 4 complete
**Status**: Pending

**User Stories**:
- As a developer, I can run tests to verify functionality
- As a new developer, I can read documentation to understand the system
- As a user, I can view API documentation

**Tasks**:
1. Write unit tests for:
   - User registration/login
   - Permission checking
   - Task CRUD operations
   - Filtering logic
2. Write integration tests for:
   - Complete user flows
   - Permission scenarios
   - JSON:API compliance
3. Update README.md with:
   - Setup instructions
   - Database setup
   - Running the application
   - API usage examples
4. Generate OpenAPI documentation
5. Add docstrings to all functions
6. Create `.env.example` file

**Acceptance Criteria**:
- Test coverage > 80%
- All critical flows have tests
- README is complete and clear
- API documentation is accurate

**Deliverables**:
- Test files in `tests/`
- Updated README.md
- `.env.example`

---

## Technology Stack (Recommended)

**Backend Framework**:
- FastAPI (latest version)

**Database**:
- MariaDB (database: "Tasks")
- aiomysql or PyMySQL (connector)
- SQLAlchemy 2.0+ (async ORM)

**Authentication & Security**:
- python-jose[cryptography] (JWT)
- passlib[bcrypt] (password hashing)
- python-multipart (form data)

**Database Migrations**:
- Alembic

**JSON:API**:
- Custom implementation (no mature FastAPI-JSONAPI library)
- OR evaluate fastapi-jsonapi if available

**Testing**:
- pytest
- pytest-asyncio
- httpx (async test client)

**Development**:
- uvicorn (ASGI server)
- python-dotenv (environment variables)

---

## Risk Management

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| JSON:API complexity | High | Medium | Research spec early, create reusable utilities |
| Permission logic bugs | High | Medium | Comprehensive testing, clear documentation |
| MariaDB compatibility | Medium | Low | Test connection early, use well-supported drivers |
| Performance with complex queries | Medium | Medium | Add indexes, use query optimization |
| Authentication vulnerabilities | High | Low | Follow security best practices, code review |

---

## Success Criteria

**Must Have**:
- ✅ All models implemented with correct relationships
- ✅ Authentication working (registration, login, JWT)
- ✅ Authorization working (role-based permissions)
- ✅ Task CRUD with permission-based filtering
- ✅ JSON:API compliance (resource objects, relationships, errors)
- ✅ MariaDB database with migrations

**Should Have**:
- ✅ Comprehensive tests
- ✅ Complete documentation
- ✅ Pagination, sorting, filtering
- ✅ Proper error handling

**Nice to Have**:
- Task search functionality
- Email notifications
- Task comments
- Activity logging

---

## Agent Assignments

### Phase 1: senior-backend-architect
- Sprint 0: Architecture & Design
- Sprint 2: Authentication & Security
- Sprint 3: Authorization & Permissions
- **Role**: Design system architecture, security implementation

### Phase 2: general-purpose agents
- Sprint 1: Foundation & Database
- Sprint 4: Task Management API
- Sprint 5: Testing & Documentation
- **Role**: Implementation, testing, documentation

---

## Communication Protocol

**Progress Updates**: Update PROJECT_PROGRESS.md after each sprint
**Decisions**: Log all architectural decisions in PROJECT_PROGRESS.md
**Blockers**: Immediately document in PROJECT_PROGRESS.md with severity
**Context**: All work logs and notes in PROJECT_PROGRESS.md

---

## Next Immediate Steps

1. ✅ Create PROJECT_PLAN.md (this document)
2. 🔄 Launch senior-backend-architect agent for Sprint 0
3. ⏳ Review architecture deliverables
4. ⏳ Approve architecture and proceed to Sprint 1
5. ⏳ Iterative development through all sprints

---

**Document Version**: 1.0
**Last Updated**: 2025-10-21
**Next Review**: After Sprint 0 completion
