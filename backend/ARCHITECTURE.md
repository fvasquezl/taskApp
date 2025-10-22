# FastAPI Task Management System - Architecture Document

**Version**: 1.0
**Date**: 2025-10-21
**Status**: Approved for Implementation
**Target Database**: MariaDB (Database: "Tasks")
**API Standard**: JSON:API v1.1 (https://jsonapi.org/)

---

## 1. Database Schema

### ERD (Entity Relationship Diagram)

```
┌─────────────────┐         ┌─────────────────┐
│     users       │         │      roles      │
├─────────────────┤         ├─────────────────┤
│ id (PK)         │         │ id (PK)         │
│ name            │         │ name            │
│ email (UNIQUE)  │         │ description     │
│ hashed_password │         │ created_at      │
│ created_at      │         └─────────────────┘
│ updated_at      │                 │
└─────────────────┘                 │
        │                           │
        │ ┌─────────────────────────┘
        │ │
        │ │  ┌──────────────────┐
        └─┼──│   user_roles     │
          │  ├──────────────────┤
          │  │ user_id (FK, PK) │
          │  │ role_id (FK, PK) │
          │  │ assigned_at      │
          │  └──────────────────┘
          │
          │  ┌──────────────────┐         ┌─────────────────┐
          └──│ role_permissions │─────────│  permissions    │
             ├──────────────────┤         ├─────────────────┤
             │ role_id (FK, PK) │         │ id (PK)         │
             │ perm_id (FK, PK) │         │ name (UNIQUE)   │
             │ granted_at       │         │ description     │
             └──────────────────┘         │ created_at      │
                                          └─────────────────┘

┌─────────────────┐
│      tasks      │
├─────────────────┤
│ id (PK)         │
│ title           │
│ slug (UNIQUE)   │
│ description     │
│ status          │──┐ ENUM: 'todo','in_progress','done','cancelled'
│ created_by (FK) │──┼─→ references users(id)
│ assigned_to(FK) │──┘  references users(id) NULLABLE
│ created_at      │
│ updated_at      │
└─────────────────┘
     Indexes:
     - idx_tasks_created_by
     - idx_tasks_assigned_to
     - idx_tasks_slug (UNIQUE)
     - idx_tasks_status
```

### Table Definitions

#### `users` Table
```sql
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

#### `roles` Table
```sql
CREATE TABLE roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_roles_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

#### `permissions` Table
```sql
CREATE TABLE permissions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    description VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_permissions_name (name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

#### `user_roles` Table (Many-to-Many)
```sql
CREATE TABLE user_roles (
    user_id INT NOT NULL,
    role_id INT NOT NULL,
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, role_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
    INDEX idx_user_roles_user (user_id),
    INDEX idx_user_roles_role (role_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

#### `role_permissions` Table (Many-to-Many)
```sql
CREATE TABLE role_permissions (
    role_id INT NOT NULL,
    permission_id INT NOT NULL,
    granted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (role_id, permission_id),
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
    FOREIGN KEY (permission_id) REFERENCES permissions(id) ON DELETE CASCADE,
    INDEX idx_role_perms_role (role_id),
    INDEX idx_role_perms_perm (permission_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

#### `tasks` Table
```sql
CREATE TABLE tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    slug VARCHAR(220) NOT NULL UNIQUE,
    description TEXT,
    status ENUM('todo', 'in_progress', 'done', 'cancelled') DEFAULT 'todo',
    created_by INT NOT NULL,
    assigned_to INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE RESTRICT,
    FOREIGN KEY (assigned_to) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_tasks_created_by (created_by),
    INDEX idx_tasks_assigned_to (assigned_to),
    INDEX idx_tasks_slug (slug),
    INDEX idx_tasks_status (status),
    INDEX idx_tasks_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

### Default Seed Data

**Roles:**
- `Admin` - Full system access
- `Manager` - Can create and assign tasks
- `Member` - Can view and complete assigned tasks

**Permissions:**
- `create_tasks` - Create new tasks
- `assign_tasks` - Assign tasks to other users
- `delete_tasks` - Delete tasks
- `view_all_tasks` - View all tasks in the system (admin only)
- `manage_users` - Manage user accounts and roles (admin only)

**Role-Permission Mapping:**
```
Admin    → [create_tasks, assign_tasks, delete_tasks, view_all_tasks, manage_users]
Manager  → [create_tasks, assign_tasks, delete_tasks]
Member   → []  (no default permissions, only sees assigned tasks)
```

---

## 2. Technology Stack

### Core Framework & Server
```
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-dotenv==1.0.0
pydantic[email]==2.5.0
pydantic-settings==2.1.0
```

**Decision**: FastAPI for async performance, automatic OpenAPI docs, and excellent type-hint support.

### Database Layer (SYNC APPROACH - RECOMMENDED)

```
# Database Driver
PyMySQL==1.1.0

# ORM
SQLAlchemy==2.0.23

# Migrations
alembic==1.13.0
```

**Why Sync over Async?**
1. **Maturity**: PyMySQL + sync SQLAlchemy is battle-tested with MariaDB
2. **Alembic Support**: Better compatibility with sync drivers
3. **Simplicity**: No async context management complexity
4. **Performance**: For CRUD operations, sync is sufficient; FastAPI still handles requests concurrently
5. **Debugging**: Easier to debug sync database calls

**Alternative (Async)**:
```
aiomysql==0.2.0
sqlalchemy[asyncio]==2.0.23
```
Use only if you need high-concurrency database operations or complex async workflows.

### Authentication & Security
```
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
bcrypt==4.1.1
```

**Choices**:
- `python-jose`: Industry-standard JWT implementation
- `passlib + bcrypt`: Secure password hashing (cost factor: 12)
- `bcrypt` v4.1+: Better performance than older versions

### JSON:API Implementation

**Decision: CUSTOM IMPLEMENTATION**

**Why not use a library?**
1. **No mature FastAPI-JSONAPI library**: Most are outdated or incomplete
2. **Control**: Full control over response format and business logic
3. **Learning**: Better understanding of JSON:API spec
4. **Lightweight**: Only implement what we need

**Implementation Strategy**:
```python
# app/core/jsonapi.py - Custom utilities
- JSONAPIResponse class
- JSONAPIError class
- Relationship builders
- Pagination helpers
- Include/sparse fieldsets handlers
```

**No additional dependencies needed** - Pydantic handles serialization.

### Testing
```
pytest==7.4.3
pytest-asyncio==0.21.1
httpx==0.25.2
faker==20.1.0
```

### Development Tools
```
black==23.11.0
flake8==6.1.0
mypy==1.7.1
```

### Complete requirements.txt
```txt
# Core Framework
fastapi==0.104.1
uvicorn[standard]==0.24.0
python-dotenv==1.0.0
pydantic[email]==2.5.0
pydantic-settings==2.1.0

# Database (Sync)
PyMySQL==1.1.0
SQLAlchemy==2.0.23
alembic==1.13.0

# Authentication & Security
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
bcrypt==4.1.1

# Testing
pytest==7.4.3
pytest-asyncio==0.21.1
httpx==0.25.2
faker==20.1.0

# Development
black==23.11.0
flake8==6.1.0
mypy==1.7.1
```

---

## 3. Authentication Flow

### Registration Flow

**Endpoint**: `POST /api/v1/auth/register`

**Request (JSON:API format)**:
```json
{
  "data": {
    "type": "users",
    "attributes": {
      "name": "John Doe",
      "email": "john@example.com",
      "password": "SecurePass123!"
    }
  }
}
```

**Process**:
1. Validate email format (Pydantic validator)
2. Check if email already exists (409 Conflict if duplicate)
3. Validate password strength (min 8 chars, complexity rules)
4. Hash password using bcrypt (cost factor: 12)
5. Create user record with default "Member" role
6. Return user resource (exclude hashed_password)

**Response** (201 Created):
```json
{
  "data": {
    "type": "users",
    "id": "1",
    "attributes": {
      "name": "John Doe",
      "email": "john@example.com",
      "created_at": "2025-10-21T10:00:00Z"
    },
    "links": {
      "self": "/api/v1/users/1"
    }
  }
}
```

### Login Flow

**Endpoint**: `POST /api/v1/auth/login`

**Request** (Form data - OAuth2 compatible):
```
POST /api/v1/auth/login
Content-Type: application/x-www-form-urlencoded

username=john@example.com&password=SecurePass123!
```

**Process**:
1. Find user by email
2. Verify password using `passlib.verify()`
3. Load user roles and permissions (eager loading)
4. Generate JWT token with claims
5. Return access token

**Response** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

### JWT Token Structure

**Claims**:
```json
{
  "sub": "1",                          // User ID (subject)
  "email": "john@example.com",         // User email
  "name": "John Doe",                  // User name
  "permissions": [                     // Flattened permissions array
    "create_tasks",
    "assign_tasks"
  ],
  "exp": 1698764400,                   // Expiration timestamp
  "iat": 1698760800,                   // Issued at timestamp
  "type": "access"                     // Token type
}
```

**Token Configuration**:
```python
SECRET_KEY = os.getenv("SECRET_KEY")  # 256-bit random key
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60  # 1 hour
```

### Password Hashing

**Implementation**:
```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)  # bcrypt cost factor: 12 (default)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)
```

**Password Requirements**:
- Minimum 8 characters
- At least one uppercase letter
- At least one lowercase letter
- At least one number
- At least one special character

### get_current_user Dependency

**Implementation Pattern**:
```python
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None:
        raise credentials_exception

    # Attach permissions to user object for easy access
    user.permissions = payload.get("permissions", [])
    return user
```

**Usage in Endpoints**:
```python
@router.get("/me")
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    return jsonapi_response("users", current_user)
```

---

## 4. Permission System

### Default Roles and Permissions

**Roles Table**:
| ID | Name    | Description                        |
|----|---------|-------------------------------------|
| 1  | Admin   | Full system access                 |
| 2  | Manager | Can create and assign tasks        |
| 3  | Member  | Can view and complete tasks        |

**Permissions Table**:
| ID | Name           | Description                     |
|----|----------------|---------------------------------|
| 1  | create_tasks   | Create new tasks                |
| 2  | assign_tasks   | Assign tasks to users           |
| 3  | delete_tasks   | Delete tasks                    |
| 4  | view_all_tasks | View all tasks (admin)          |
| 5  | manage_users   | Manage users and roles          |

**Role-Permission Mapping** (role_permissions table):
```
Admin (1)   → [1, 2, 3, 4, 5]  (all permissions)
Manager (2) → [1, 2, 3]         (create, assign, delete)
Member (3)  → []                (no default permissions)
```

### Permission Checking Flow

**1. User → Roles → Permissions Lookup**

When user logs in, flatten permissions into JWT:
```python
def get_user_permissions(user_id: int, db: Session) -> List[str]:
    """
    Query to get all permissions for a user through their roles.
    """
    result = db.execute(text("""
        SELECT DISTINCT p.name
        FROM permissions p
        JOIN role_permissions rp ON p.id = rp.permission_id
        JOIN user_roles ur ON rp.role_id = ur.role_id
        WHERE ur.user_id = :user_id
    """), {"user_id": user_id})

    return [row[0] for row in result]
```

**2. Permission Dependency Pattern**

```python
from functools import wraps
from fastapi import HTTPException, status

def require_permission(permission: str):
    """
    Dependency factory to check if user has required permission.
    """
    async def permission_checker(current_user: User = Depends(get_current_user)):
        if permission not in current_user.permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission '{permission}' required"
            )
        return current_user
    return permission_checker

# Usage in endpoint
@router.post("/tasks")
async def create_task(
    task_data: TaskCreate,
    current_user: User = Depends(require_permission("create_tasks")),
    db: Session = Depends(get_db)
):
    # User has create_tasks permission
    ...
```

**3. Alternative: Check Permissions in Service Layer**

```python
class TaskService:
    def check_permission(self, user: User, permission: str):
        if permission not in user.permissions:
            raise PermissionDeniedError(f"Missing permission: {permission}")

    def create_task(self, user: User, task_data: dict, db: Session):
        self.check_permission(user, "create_tasks")
        # Create task logic
```

**Recommendation**: Use **dependency-based permission checking** for clarity and reusability.

### Permission-Based Task Filtering

**Business Rules**:
1. Users with `create_tasks` permission see:
   - Tasks they created (`created_by = user.id`)
   - Tasks they assigned to others (`created_by = user.id AND assigned_to IS NOT NULL`)

2. Users without `create_tasks` permission see:
   - Only tasks assigned to them (`assigned_to = user.id`)

**SQL Query Implementation**:

```python
def get_tasks_for_user(user: User, db: Session) -> List[Task]:
    """
    Return tasks based on user permissions.
    """
    query = db.query(Task)

    if "view_all_tasks" in user.permissions:
        # Admin: see everything
        return query.all()

    elif "create_tasks" in user.permissions:
        # Manager: see tasks they created OR assigned
        query = query.filter(
            or_(
                Task.created_by == user.id,
                Task.assigned_to == user.id
            )
        )
    else:
        # Member: see only tasks assigned to them
        query = query.filter(Task.assigned_to == user.id)

    return query.all()
```

**Optimized with Index Usage**:
```sql
-- Query for Manager (has create_tasks)
SELECT * FROM tasks
WHERE created_by = ? OR assigned_to = ?
-- Uses: idx_tasks_created_by, idx_tasks_assigned_to

-- Query for Member (no create_tasks)
SELECT * FROM tasks
WHERE assigned_to = ?
-- Uses: idx_tasks_assigned_to
```

### Permission Check Timing

**Where to check permissions?**

| Layer       | Check Type              | Example                          |
|-------------|-------------------------|----------------------------------|
| Endpoint    | Route-level protection  | `require_permission("create")`  |
| Service     | Business logic control  | Can user assign to specific user?|
| Database    | Row-level filtering     | Filter tasks by visibility rules |

**Best Practice**: Use layered approach:
1. **Endpoint**: Verify user has general permission
2. **Service**: Verify user can perform specific action on specific resource
3. **Database**: Filter results based on visibility rules

---

## 5. JSON:API Response Format

### JSON:API Response Structure

All responses follow the [JSON:API v1.1 specification](https://jsonapi.org/format/).

#### GET /api/v1/tasks (List Response)

```json
{
  "data": [
    {
      "type": "tasks",
      "id": "1",
      "attributes": {
        "title": "Implement authentication",
        "slug": "implement-authentication",
        "description": "Add JWT authentication to the API",
        "status": "in_progress",
        "created_at": "2025-10-21T09:00:00Z",
        "updated_at": "2025-10-21T10:00:00Z"
      },
      "relationships": {
        "created_by": {
          "data": { "type": "users", "id": "2" },
          "links": {
            "self": "/api/v1/tasks/1/relationships/created-by",
            "related": "/api/v1/tasks/1/created-by"
          }
        },
        "assigned_to": {
          "data": { "type": "users", "id": "3" },
          "links": {
            "self": "/api/v1/tasks/1/relationships/assigned-to",
            "related": "/api/v1/tasks/1/assigned-to"
          }
        }
      },
      "links": {
        "self": "/api/v1/tasks/1"
      }
    },
    {
      "type": "tasks",
      "id": "2",
      "attributes": {
        "title": "Setup database",
        "slug": "setup-database",
        "description": "Configure MariaDB connection",
        "status": "done",
        "created_at": "2025-10-20T14:00:00Z",
        "updated_at": "2025-10-21T08:00:00Z"
      },
      "relationships": {
        "created_by": {
          "data": { "type": "users", "id": "2" }
        },
        "assigned_to": {
          "data": null
        }
      },
      "links": {
        "self": "/api/v1/tasks/2"
      }
    }
  ],
  "included": [
    {
      "type": "users",
      "id": "2",
      "attributes": {
        "name": "Jane Manager",
        "email": "jane@example.com"
      },
      "links": {
        "self": "/api/v1/users/2"
      }
    },
    {
      "type": "users",
      "id": "3",
      "attributes": {
        "name": "Bob Developer",
        "email": "bob@example.com"
      },
      "links": {
        "self": "/api/v1/users/3"
      }
    }
  ],
  "meta": {
    "total": 2,
    "page": {
      "number": 1,
      "size": 10,
      "total_pages": 1
    }
  },
  "links": {
    "self": "/api/v1/tasks?page[number]=1&page[size]=10",
    "first": "/api/v1/tasks?page[number]=1&page[size]=10",
    "last": "/api/v1/tasks?page[number]=1&page[size]=10"
  }
}
```

**Query Parameters** (JSON:API standard):
```
GET /api/v1/tasks?
  page[number]=1&
  page[size]=10&
  sort=-created_at&
  filter[status]=in_progress&
  include=created_by,assigned_to&
  fields[tasks]=title,status&
  fields[users]=name,email
```

#### GET /api/v1/tasks/{id} (Single Resource)

```json
{
  "data": {
    "type": "tasks",
    "id": "1",
    "attributes": {
      "title": "Implement authentication",
      "slug": "implement-authentication",
      "description": "Add JWT authentication to the API",
      "status": "in_progress",
      "created_at": "2025-10-21T09:00:00Z",
      "updated_at": "2025-10-21T10:00:00Z"
    },
    "relationships": {
      "created_by": {
        "data": { "type": "users", "id": "2" },
        "links": {
          "self": "/api/v1/tasks/1/relationships/created-by",
          "related": "/api/v1/tasks/1/created-by"
        }
      },
      "assigned_to": {
        "data": { "type": "users", "id": "3" },
        "links": {
          "self": "/api/v1/tasks/1/relationships/assigned-to",
          "related": "/api/v1/tasks/1/assigned-to"
        }
      }
    },
    "links": {
      "self": "/api/v1/tasks/1"
    }
  },
  "included": [
    {
      "type": "users",
      "id": "2",
      "attributes": {
        "name": "Jane Manager",
        "email": "jane@example.com"
      }
    },
    {
      "type": "users",
      "id": "3",
      "attributes": {
        "name": "Bob Developer",
        "email": "bob@example.com"
      }
    }
  ]
}
```

#### POST /api/v1/tasks (Create Resource)

**Request**:
```json
{
  "data": {
    "type": "tasks",
    "attributes": {
      "title": "Write documentation",
      "description": "Create API documentation"
    },
    "relationships": {
      "assigned_to": {
        "data": { "type": "users", "id": "5" }
      }
    }
  }
}
```

**Response** (201 Created):
```json
{
  "data": {
    "type": "tasks",
    "id": "3",
    "attributes": {
      "title": "Write documentation",
      "slug": "write-documentation",
      "description": "Create API documentation",
      "status": "todo",
      "created_at": "2025-10-21T11:00:00Z",
      "updated_at": "2025-10-21T11:00:00Z"
    },
    "relationships": {
      "created_by": {
        "data": { "type": "users", "id": "2" }
      },
      "assigned_to": {
        "data": { "type": "users", "id": "5" }
      }
    },
    "links": {
      "self": "/api/v1/tasks/3"
    }
  }
}
```

**Location Header**: `Location: /api/v1/tasks/3`

#### PATCH /api/v1/tasks/{id}/relationships/assigned-to (Update Relationship)

**Request**:
```json
{
  "data": { "type": "users", "id": "7" }
}
```

**Response** (200 OK):
```json
{
  "data": { "type": "users", "id": "7" },
  "links": {
    "self": "/api/v1/tasks/1/relationships/assigned-to",
    "related": "/api/v1/tasks/1/assigned-to"
  }
}
```

#### Error Response Format

**Structure** (JSON:API errors):
```json
{
  "errors": [
    {
      "status": "403",
      "code": "PERMISSION_DENIED",
      "title": "Permission Denied",
      "detail": "You do not have permission to create tasks",
      "source": {
        "pointer": "/data/attributes/title"
      }
    }
  ]
}
```

**Common Error Codes**:
```python
# Authentication Errors
401 UNAUTHORIZED          → "AUTHENTICATION_REQUIRED"
401 UNAUTHORIZED          → "INVALID_TOKEN"

# Authorization Errors
403 FORBIDDEN             → "PERMISSION_DENIED"
403 FORBIDDEN             → "RESOURCE_FORBIDDEN"

# Validation Errors
400 BAD_REQUEST           → "VALIDATION_ERROR"
422 UNPROCESSABLE_ENTITY  → "INVALID_ATTRIBUTE"

# Resource Errors
404 NOT_FOUND             → "RESOURCE_NOT_FOUND"
409 CONFLICT              → "RESOURCE_CONFLICT" (duplicate email/slug)

# Server Errors
500 INTERNAL_SERVER_ERROR → "INTERNAL_ERROR"
```

**Multiple Validation Errors**:
```json
{
  "errors": [
    {
      "status": "422",
      "code": "VALIDATION_ERROR",
      "title": "Invalid Attribute",
      "detail": "Title must be at least 3 characters",
      "source": { "pointer": "/data/attributes/title" }
    },
    {
      "status": "422",
      "code": "VALIDATION_ERROR",
      "title": "Invalid Attribute",
      "detail": "Description is required",
      "source": { "pointer": "/data/attributes/description" }
    }
  ]
}
```

---

## 6. API Endpoints

### Endpoint Summary

| Method | Endpoint                                  | Auth | Permission       | Description                    |
|--------|-------------------------------------------|------|------------------|--------------------------------|
| POST   | `/api/v1/auth/register`                  | No   | -                | Register new user              |
| POST   | `/api/v1/auth/login`                     | No   | -                | Login and get JWT              |
| GET    | `/api/v1/auth/me`                        | Yes  | -                | Get current user info          |
| GET    | `/api/v1/users`                          | Yes  | manage_users     | List all users (admin)         |
| GET    | `/api/v1/users/{id}`                     | Yes  | -                | Get user by ID                 |
| PATCH  | `/api/v1/users/{id}`                     | Yes  | manage_users     | Update user                    |
| POST   | `/api/v1/users/{id}/relationships/roles` | Yes  | manage_users     | Assign role to user            |
| GET    | `/api/v1/tasks`                          | Yes  | -                | List tasks (filtered)          |
| POST   | `/api/v1/tasks`                          | Yes  | create_tasks     | Create new task                |
| GET    | `/api/v1/tasks/{id}`                     | Yes  | -                | Get task by ID                 |
| PATCH  | `/api/v1/tasks/{id}`                     | Yes  | -                | Update task (owner only)       |
| DELETE | `/api/v1/tasks/{id}`                     | Yes  | delete_tasks     | Delete task                    |
| PATCH  | `/api/v1/tasks/{id}/relationships/assigned-to` | Yes | assign_tasks | Assign task to user      |
| GET    | `/api/v1/roles`                          | Yes  | manage_users     | List all roles                 |
| POST   | `/api/v1/roles`                          | Yes  | manage_users     | Create new role (admin)        |

### Detailed Endpoint Specifications

#### Authentication Endpoints

**POST /api/v1/auth/register**
- **Auth Required**: No
- **Request**: JSON:API user object with password
- **Response**: 201 Created with user resource
- **Errors**: 409 if email exists, 422 if validation fails

**POST /api/v1/auth/login**
- **Auth Required**: No
- **Request**: Form data (username=email, password)
- **Response**: 200 OK with `{ access_token, token_type, expires_in }`
- **Errors**: 401 if credentials invalid

**GET /api/v1/auth/me**
- **Auth Required**: Yes
- **Response**: 200 OK with current user resource + roles/permissions
- **Errors**: 401 if token invalid

#### Task Endpoints

**GET /api/v1/tasks**
- **Auth Required**: Yes
- **Permissions**: Automatic filtering based on user permissions
- **Query Params**:
  - `page[number]`, `page[size]` - Pagination
  - `sort` - Sort by field (e.g., `-created_at`)
  - `filter[status]`, `filter[assigned_to]` - Filtering
  - `include` - Include relationships (e.g., `created_by,assigned_to`)
  - `fields[tasks]` - Sparse fieldsets
- **Response**: 200 OK with tasks array + pagination meta
- **Business Logic**: Applies permission-based filtering automatically

**POST /api/v1/tasks**
- **Auth Required**: Yes
- **Permissions**: `create_tasks`
- **Request**: JSON:API task object
- **Response**: 201 Created with task resource
- **Side Effects**:
  - Auto-generate unique slug from title
  - Set `created_by` to current user
  - Set `status` to "todo" by default
- **Errors**: 403 if no permission, 422 if validation fails

**GET /api/v1/tasks/{id}**
- **Auth Required**: Yes
- **Response**: 200 OK with task resource
- **Errors**: 404 if not found, 403 if user cannot view task

**PATCH /api/v1/tasks/{id}**
- **Auth Required**: Yes
- **Permissions**: User must be task creator (owner check)
- **Request**: JSON:API task object (partial update)
- **Response**: 200 OK with updated task
- **Errors**: 403 if not owner, 404 if not found

**DELETE /api/v1/tasks/{id}**
- **Auth Required**: Yes
- **Permissions**: `delete_tasks` AND must be creator
- **Response**: 204 No Content
- **Errors**: 403 if not authorized, 404 if not found

**PATCH /api/v1/tasks/{id}/relationships/assigned-to**
- **Auth Required**: Yes
- **Permissions**: `assign_tasks` OR task creator
- **Request**: JSON:API relationship object
- **Response**: 200 OK with relationship data
- **Errors**: 403 if not authorized, 404 if task or user not found

#### User & Role Endpoints

**GET /api/v1/users**
- **Auth Required**: Yes
- **Permissions**: `manage_users`
- **Response**: 200 OK with users array
- **Query Params**: Pagination, filtering, sorting (JSON:API)

**POST /api/v1/users/{id}/relationships/roles**
- **Auth Required**: Yes
- **Permissions**: `manage_users`
- **Request**: `{ "data": [{ "type": "roles", "id": "2" }] }`
- **Response**: 200 OK with updated roles relationship
- **Side Effects**: Replaces all user roles with provided roles

**GET /api/v1/roles**
- **Auth Required**: Yes
- **Permissions**: `manage_users`
- **Response**: 200 OK with roles array + associated permissions

---

## 7. Security Best Practices

### OWASP Top 10 Mitigations

#### 1. Broken Access Control (A01:2021)
**Risks**:
- Users accessing tasks they shouldn't see
- Unauthorized role/permission modifications
- Bypassing permission checks

**Mitigations**:
- ✅ **Enforce permission checks at multiple layers** (endpoint → service → database)
- ✅ **Default deny**: Require explicit permission grants
- ✅ **Row-level security**: Filter tasks based on user permissions in SQL queries
- ✅ **Owner checks**: Verify user owns resource before allowing modification
- ✅ **Never trust client-side data**: Ignore `created_by` from requests, use JWT user

**Implementation**:
```python
# BAD: Trust client data
created_by = request_data.get("created_by")  # ❌ Attacker can set this

# GOOD: Use authenticated user
created_by = current_user.id  # ✅ From JWT token
```

#### 2. Cryptographic Failures (A02:2021)
**Risks**:
- Passwords stored in plaintext
- Weak JWT secrets
- Unencrypted database connections

**Mitigations**:
- ✅ **Hash passwords with bcrypt** (cost factor: 12)
- ✅ **Strong JWT secret**: 256-bit random key (store in environment variable)
- ✅ **TLS/SSL for database**: Use `ssl=True` in connection string (production)
- ✅ **Never log sensitive data**: Exclude passwords, tokens from logs
- ✅ **Secure cookie settings**: `httponly=True, secure=True, samesite='lax'` (if using cookies)

**Configuration**:
```python
# .env
SECRET_KEY=<256-bit-random-key>  # openssl rand -hex 32
DATABASE_URL=mysql+pymysql://user:pass@host/db?ssl=true

# Password hashing
BCRYPT_COST_FACTOR=12  # Balance security vs performance
```

#### 3. Injection (A03:2021)
**Risks**:
- SQL injection in raw queries
- NoSQL injection in filters
- Command injection

**Mitigations**:
- ✅ **Use ORM exclusively**: SQLAlchemy parameterizes all queries
- ✅ **Avoid raw SQL**: If necessary, use bound parameters
- ✅ **Validate all inputs**: Pydantic schemas validate types and formats
- ✅ **Escape special characters**: In search/filter queries

**Implementation**:
```python
# BAD: SQL Injection vulnerable
db.execute(f"SELECT * FROM tasks WHERE title = '{title}'")  # ❌

# GOOD: Parameterized query
db.execute(text("SELECT * FROM tasks WHERE title = :title"), {"title": title})  # ✅

# BEST: Use ORM
db.query(Task).filter(Task.title == title).all()  # ✅
```

#### 4. Insecure Design (A04:2021)
**Risks**:
- Missing rate limiting (brute force attacks)
- No audit logging
- Insufficient input validation

**Mitigations**:
- ✅ **Rate limiting**: 5 login attempts per minute per IP
- ✅ **Audit logging**: Log all authentication events, permission checks
- ✅ **Input validation**: Pydantic models validate all request data
- ✅ **Fail securely**: Default to deny access on errors

**Rate Limiting Example**:
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/v1/auth/login")
@limiter.limit("5/minute")  # 5 attempts per minute
async def login(...):
    ...
```

#### 5. Security Misconfiguration (A05:2021)
**Risks**:
- Debug mode enabled in production
- Verbose error messages leaking info
- Missing security headers

**Mitigations**:
- ✅ **Disable debug mode in production**: `DEBUG=False`
- ✅ **Generic error messages**: Don't expose stack traces to clients
- ✅ **Security headers**: HSTS, X-Content-Type-Options, X-Frame-Options
- ✅ **CORS whitelist**: Only allow specific origins
- ✅ **Remove default credentials**: No default admin accounts

**Security Headers**:
```python
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.example.com"],  # Whitelist
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
    max_age=3600,
)

# Security headers
@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
```

### Additional Security Measures

#### SQL Injection Prevention
- Use SQLAlchemy ORM for all queries
- Never concatenate user input into SQL strings
- Use bound parameters for raw queries

#### CORS Configuration
```python
# Development
allow_origins=["http://localhost:3000", "http://localhost:5173"]

# Production
allow_origins=["https://app.example.com"]
```

#### Rate Limiting Strategy
```python
# Install: slowapi
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

# Apply to sensitive endpoints
@limiter.limit("5/minute")   # Login
@limiter.limit("10/minute")  # Registration
@limiter.limit("100/hour")   # API endpoints
```

#### Logging Strategy
**What to Log**:
- ✅ Authentication attempts (success/failure)
- ✅ Permission denials (403 errors)
- ✅ Resource creation/modification/deletion
- ✅ Failed validation attempts
- ✅ Database connection errors

**What NOT to Log**:
- ❌ Passwords (plaintext or hashed)
- ❌ JWT tokens
- ❌ Session IDs
- ❌ Credit card numbers, PII

**Implementation**:
```python
import logging

logger = logging.getLogger(__name__)

# Good logging
logger.info(f"User {user.id} logged in successfully")
logger.warning(f"Failed login attempt for email: {email}")
logger.error(f"Permission denied: User {user.id} attempted to access task {task.id}")

# Bad logging
logger.info(f"User logged in with password: {password}")  # ❌ Never log passwords
```

---

## 8. Key Architectural Decisions

### Decision 1: Async SQLAlchemy or Sync?

**DECISION: SYNC SQLALCHEMY** ✅

**Rationale**:
1. **Maturity**: PyMySQL has excellent MariaDB compatibility and years of production use
2. **Alembic Support**: Sync drivers have better migration support
3. **Simplicity**: No async context managers, easier error handling
4. **FastAPI Concurrency**: FastAPI still handles requests concurrently via Starlette's thread pool
5. **Performance**: For CRUD operations, sync is sufficient; database is rarely the bottleneck

**When to Use Async**:
- High-concurrency scenarios (>1000 concurrent requests)
- Complex async workflows (WebSockets, long-polling)
- Microservices with many async I/O operations

**Trade-offs**:
- **Pros**: Simpler code, better debugging, stable ecosystem
- **Cons**: Slightly lower max throughput under extreme load

**Implementation**:
```python
# database.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

SQLALCHEMY_DATABASE_URL = "mysql+pymysql://user:pass@localhost/Tasks"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_pre_ping=True,  # Check connection health
    pool_size=10,
    max_overflow=20
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

---

### Decision 2: Custom JSON:API or Library?

**DECISION: CUSTOM IMPLEMENTATION** ✅

**Rationale**:
1. **No Mature Library**: `fastapi-jsonapi` is outdated and doesn't support FastAPI 0.100+
2. **Learning Opportunity**: Full understanding of JSON:API spec
3. **Control**: Customize response format for business needs
4. **Lightweight**: Only implement features we need (pagination, relationships, errors)
5. **Pydantic Integration**: Native support for Pydantic models

**What to Build**:
```python
# app/core/jsonapi.py

from typing import List, Dict, Any, Optional
from pydantic import BaseModel

class JSONAPIResource(BaseModel):
    type: str
    id: str
    attributes: Dict[str, Any]
    relationships: Optional[Dict[str, Any]] = None
    links: Optional[Dict[str, str]] = None

class JSONAPIResponse(BaseModel):
    data: JSONAPIResource | List[JSONAPIResource]
    included: Optional[List[JSONAPIResource]] = None
    meta: Optional[Dict[str, Any]] = None
    links: Optional[Dict[str, str]] = None

class JSONAPIError(BaseModel):
    status: str
    code: str
    title: str
    detail: str
    source: Optional[Dict[str, str]] = None

def jsonapi_response(
    resource_type: str,
    data: Any,
    include: Optional[List[str]] = None,
    meta: Optional[Dict] = None
) -> JSONAPIResponse:
    """
    Convert SQLAlchemy model(s) to JSON:API response.
    """
    # Implementation here
    ...
```

**Trade-offs**:
- **Pros**: Full control, no dependency on unmaintained libraries, tailored to our needs
- **Cons**: More initial development time, need to handle edge cases

---

### Decision 3: Where to Check Permissions?

**DECISION: LAYERED APPROACH** ✅

**Strategy**:

**Layer 1 - Endpoint (Route-level)**:
```python
@router.post("/tasks")
async def create_task(
    current_user: User = Depends(require_permission("create_tasks")),  # ✅ Check here
    db: Session = Depends(get_db)
):
    # User has permission to create tasks
    ...
```
**Purpose**: Prevent unauthorized access early

**Layer 2 - Service (Business Logic)**:
```python
class TaskService:
    def assign_task(self, task: Task, user: User, assignee_id: int):
        # Check if user can assign this specific task
        if task.created_by != user.id and "assign_tasks" not in user.permissions:
            raise PermissionDeniedError("Cannot assign tasks you didn't create")
        ...
```
**Purpose**: Enforce resource-specific rules

**Layer 3 - Database (Query Filtering)**:
```python
def get_tasks(user: User, db: Session):
    query = db.query(Task)

    # Filter based on permissions
    if "view_all_tasks" not in user.permissions:
        if "create_tasks" in user.permissions:
            query = query.filter(
                or_(Task.created_by == user.id, Task.assigned_to == user.id)
            )
        else:
            query = query.filter(Task.assigned_to == user.id)

    return query.all()
```
**Purpose**: Ensure users only see data they're allowed to see

**Why Layered?**
- **Defense in Depth**: Multiple checkpoints reduce risk of bypasses
- **Separation of Concerns**: Each layer handles different aspects
- **Clarity**: Clear intent at each level

---

### Decision 4: How to Generate Unique Slugs?

**DECISION: TITLE-BASED SLUG WITH COLLISION HANDLING** ✅

**Algorithm**:
```python
import re
from slugify import slugify  # pip install python-slugify

def generate_unique_slug(title: str, db: Session, task_id: Optional[int] = None) -> str:
    """
    Generate unique slug from title.

    1. Convert title to lowercase, replace spaces with hyphens
    2. Remove special characters
    3. If collision, append counter (-2, -3, etc.)
    """
    base_slug = slugify(title, max_length=200, lowercase=True)

    if not base_slug:  # Edge case: title with only special chars
        base_slug = "task"

    slug = base_slug
    counter = 1

    while True:
        # Check if slug exists (excluding current task if updating)
        query = db.query(Task).filter(Task.slug == slug)
        if task_id:
            query = query.filter(Task.id != task_id)

        if not query.first():
            return slug

        # Collision: append counter
        counter += 1
        slug = f"{base_slug}-{counter}"
```

**Usage**:
```python
# On task creation
task = Task(
    title="Implement Authentication",
    slug=generate_unique_slug("Implement Authentication", db),
    ...
)
# Result: "implement-authentication"

# On collision
task2 = Task(
    title="Implement Authentication",  # Same title
    slug=generate_unique_slug("Implement Authentication", db),
    ...
)
# Result: "implement-authentication-2"
```

**Edge Cases**:
- Empty title → Default to "task"
- Special characters only → Default to "task"
- Very long titles → Truncate to 200 chars
- Unicode characters → Transliterate to ASCII

**Alternative Considered**: UUID-based slugs (`task-a3f5c2d1`) - Rejected because not human-readable

---

### Decision 5: JWT Expiration Time?

**DECISION: 1 HOUR (3600 seconds)** ✅

**Rationale**:
1. **Security**: Short expiration reduces risk if token is stolen
2. **Usability**: 1 hour is reasonable for API usage without constant re-auth
3. **Industry Standard**: Many APIs use 15 min - 2 hours

**Configuration**:
```python
# config.py
ACCESS_TOKEN_EXPIRE_MINUTES = 60  # 1 hour
```

**Refresh Token Strategy** (Future Enhancement):
```python
# For future implementation
ACCESS_TOKEN_EXPIRE_MINUTES = 15   # 15 minutes
REFRESH_TOKEN_EXPIRE_DAYS = 30     # 30 days

# Endpoint: POST /api/v1/auth/refresh
# Request: { "refresh_token": "..." }
# Response: { "access_token": "...", "token_type": "bearer" }
```

**Why Not Longer?**
- 24 hours: Too risky if token is compromised
- No expiration: Major security risk

**Why Not Shorter?**
- 5 minutes: Poor user experience, constant re-authentication
- 30 seconds: Only suitable for very sensitive operations

**Best Practice**: For mobile apps or long-lived sessions, implement refresh tokens in Sprint 6 (future enhancement).

---

## 9. Project Structure

```
tasks/
├── app/
│   ├── __init__.py
│   ├── main.py                      # FastAPI app initialization, middleware
│   ├── config.py                    # Settings (Pydantic BaseSettings)
│   ├── database.py                  # Database session, engine
│   │
│   ├── models/                      # SQLAlchemy ORM models
│   │   ├── __init__.py
│   │   ├── user.py                  # User model
│   │   ├── task.py                  # Task model
│   │   ├── role.py                  # Role model
│   │   ├── permission.py            # Permission model
│   │   └── associations.py          # user_roles, role_permissions
│   │
│   ├── schemas/                     # Pydantic schemas
│   │   ├── __init__.py
│   │   ├── user.py                  # UserCreate, UserResponse
│   │   ├── task.py                  # TaskCreate, TaskUpdate, TaskResponse
│   │   ├── auth.py                  # Token, LoginRequest
│   │   └── jsonapi.py               # JSONAPIResponse, JSONAPIError
│   │
│   ├── api/                         # API routes
│   │   ├── __init__.py
│   │   ├── deps.py                  # Dependencies (get_db, get_current_user)
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── auth.py              # /auth/register, /auth/login, /auth/me
│   │       ├── tasks.py             # /tasks CRUD + relationships
│   │       ├── users.py             # /users CRUD + role assignment
│   │       └── roles.py             # /roles CRUD (admin only)
│   │
│   ├── core/                        # Core utilities
│   │   ├── __init__.py
│   │   ├── security.py              # hash_password, verify, create_access_token
│   │   ├── permissions.py           # require_permission, get_user_permissions
│   │   ├── jsonapi.py               # jsonapi_response, jsonapi_error
│   │   └── slugify.py               # generate_unique_slug
│   │
│   └── services/                    # Business logic layer
│       ├── __init__.py
│       ├── user_service.py          # User creation, role assignment
│       └── task_service.py          # Task filtering, assignment logic
│
├── alembic/                         # Database migrations
│   ├── versions/
│   │   └── 001_initial_schema.py
│   ├── env.py
│   └── script.py.mako
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                  # Pytest fixtures (test db, client)
│   ├── test_auth.py                 # Authentication tests
│   ├── test_tasks.py                # Task CRUD tests
│   ├── test_permissions.py          # Permission filtering tests
│   └── test_jsonapi.py              # JSON:API compliance tests
│
├── scripts/
│   └── seed_data.py                 # Seed default roles/permissions
│
├── .env.example                     # Environment variables template
├── .env                             # Environment variables (gitignored)
├── alembic.ini                      # Alembic configuration
├── requirements.txt                 # Python dependencies
├── README.md                        # Setup and usage guide
├── ARCHITECTURE.md                  # This document
├── PROJECT_PLAN.md                  # Project plan
└── PROJECT_PROGRESS.md              # Progress tracking
```

---

## 10. Environment Configuration

### .env.example
```bash
# Application
APP_NAME="Task Management API"
DEBUG=False
ENVIRONMENT=production

# Database
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/Tasks
DATABASE_ECHO=False

# Security
SECRET_KEY=your-256-bit-secret-key-here  # openssl rand -hex 32
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# CORS
CORS_ORIGINS=https://app.example.com,https://admin.example.com

# Rate Limiting
RATE_LIMIT_ENABLED=True
LOGIN_RATE_LIMIT=5/minute
API_RATE_LIMIT=100/minute
```

---

## 11. Implementation Checklist

### Sprint 0 Deliverables ✅
- [x] Database schema design (ERD)
- [x] Technology stack selection
- [x] Authentication flow design
- [x] Permission system design
- [x] JSON:API response format examples
- [x] API endpoint specifications
- [x] Security best practices
- [x] Architectural decisions documented

### Next Steps (Sprint 1)
1. Install dependencies from requirements.txt
2. Create `.env` file from `.env.example`
3. Setup MariaDB database (create "Tasks" database)
4. Implement SQLAlchemy models
5. Configure Alembic
6. Create initial migration
7. Run migration to create tables
8. Create seed data script (roles, permissions, admin user)

---

## 12. Database Connection String Examples

### Development (Local MariaDB)
```
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/Tasks
```

### Production (SSL Enabled)
```
DATABASE_URL=mysql+pymysql://user:pass@db.example.com:3306/Tasks?ssl_ca=/path/to/ca.pem
```

### Docker Compose
```yaml
services:
  db:
    image: mariadb:11.2
    environment:
      MYSQL_ROOT_PASSWORD: rootpass
      MYSQL_DATABASE: Tasks
      MYSQL_USER: taskuser
      MYSQL_PASSWORD: taskpass
    ports:
      - "3306:3306"

# Connection string:
# DATABASE_URL=mysql+pymysql://taskuser:taskpass@localhost:3306/Tasks
```

---

## 13. Testing Strategy

### Test Categories

**1. Unit Tests**
- Password hashing/verification
- JWT token creation/validation
- Slug generation
- Permission checking logic
- JSON:API response formatting

**2. Integration Tests**
- User registration → Login → Access protected endpoint
- Create task → Assign task → Verify visibility
- Permission-based task filtering
- Relationship endpoints

**3. Security Tests**
- SQL injection attempts
- Invalid JWT tokens
- Permission bypass attempts
- Rate limiting enforcement

### Test Database Strategy
```python
# conftest.py
@pytest.fixture(scope="session")
def test_db():
    # Create test database
    engine = create_engine("mysql+pymysql://root:pass@localhost/Tasks_Test")
    Base.metadata.create_all(engine)
    yield SessionLocal()
    Base.metadata.drop_all(engine)
```

---

## Appendix: Glossary

**JSON:API**: Specification for building APIs in JSON (https://jsonapi.org/)
**RBAC**: Role-Based Access Control
**JWT**: JSON Web Token (RFC 7519)
**ORM**: Object-Relational Mapping
**CORS**: Cross-Origin Resource Sharing
**OWASP**: Open Web Application Security Project
**bcrypt**: Password hashing algorithm
**Slug**: URL-friendly identifier (e.g., "my-task-title")

---

**Document Status**: Ready for Implementation
**Next Phase**: Sprint 1 - Foundation & Database
**Estimated Implementation Time**: 5-6 sprints (10-12 development sessions)

---

**Architecture Sign-off**:
- Senior Backend Architect: Approved ✅
- Date: 2025-10-21
