"""
Seed data script to populate default roles, permissions, and admin user.

Run this script after running migrations:
    python app/seed_data.py

This creates:
- Roles: Admin, Manager, Member
- Permissions: create_tasks, assign_tasks, delete_tasks, view_all_tasks, manage_users
- Admin user: admin@example.com / Admin123!
"""

from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.core.utils import generate_slug
from app.database import SessionLocal, engine, Base
from app.models import Permission, Role, Task, User
from app.models.task import TaskStatus

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash password using bcrypt with cost factor 12."""
    return pwd_context.hash(password)


def create_permissions(db: Session):
    """Create default permissions."""
    permissions_data = [
        {"name": "create_tasks", "description": "Create new tasks"},
        {"name": "assign_tasks", "description": "Assign tasks to users"},
        {"name": "delete_tasks", "description": "Delete tasks"},
        {
            "name": "view_all_tasks",
            "description": "View all tasks in the system (admin only)",
        },
        {
            "name": "manage_users",
            "description": "Manage user accounts and roles (admin only)",
        },
    ]

    permissions = {}
    for perm_data in permissions_data:
        # Check if permission already exists
        existing = (
            db.query(Permission).filter(Permission.name == perm_data["name"]).first()
        )
        if existing:
            permissions[perm_data["name"]] = existing
            print(f"  Permission '{perm_data['name']}' already exists")
        else:
            perm = Permission(**perm_data)
            db.add(perm)
            db.flush()  # Flush to get the ID
            permissions[perm_data["name"]] = perm
            print(f"  Created permission: {perm_data['name']}")

    db.commit()
    return permissions


def create_roles(db: Session, permissions: dict):
    """Create default roles with permissions."""
    roles_data = [
        {
            "name": "Admin",
            "description": "Full system access",
            "permissions": [
                "create_tasks",
                "assign_tasks",
                "delete_tasks",
                "view_all_tasks",
                "manage_users",
            ],
        },
        {
            "name": "Manager",
            "description": "Can create and assign tasks",
            "permissions": ["create_tasks", "assign_tasks", "delete_tasks"],
        },
        {
            "name": "Member",
            "description": "Can view and complete assigned tasks",
            "permissions": [],  # No default permissions
        },
    ]

    roles = {}
    for role_data in roles_data:
        # Check if role already exists
        existing = db.query(Role).filter(Role.name == role_data["name"]).first()
        if existing:
            roles[role_data["name"]] = existing
            print(f"  Role '{role_data['name']}' already exists")
        else:
            # Create role
            role = Role(name=role_data["name"], description=role_data["description"])

            # Assign permissions to role
            for perm_name in role_data["permissions"]:
                if perm_name in permissions:
                    role.permissions.append(permissions[perm_name])

            db.add(role)
            db.flush()  # Flush to get the ID
            roles[role_data["name"]] = role
            print(
                f"  Created role: {role_data['name']} with {len(role_data['permissions'])} permissions"
            )

    db.commit()
    return roles


def create_admin_user(db: Session, roles: dict):
    """Create default admin user."""
    admin_email = "admin@example.com"

    # Check if admin user already exists
    existing = db.query(User).filter(User.email == admin_email).first()
    if existing:
        print(f"  Admin user '{admin_email}' already exists")
        return existing

    # Create admin user
    admin_user = User(
        name="System Administrator",
        email=admin_email,
        hashed_password=hash_password("Admin123!"),
    )

    # Assign Admin role
    if "Admin" in roles:
        admin_user.roles.append(roles["Admin"])

    db.add(admin_user)
    db.commit()
    db.refresh(admin_user)

    print(f"  Created admin user: {admin_email}")
    print(f"  Default password: Admin123!")
    print(f"  !!! IMPORTANT: Change this password after first login !!!")

    return admin_user


def create_sample_users(db: Session, roles: dict):
    """Create sample users for testing."""
    sample_users_data = [
        {
            "name": "Jane Manager",
            "email": "manager@example.com",
            "password": "Manager123!",
            "role": "Manager",
        },
        {
            "name": "Bob Developer",
            "email": "developer@example.com",
            "password": "Developer123!",
            "role": "Member",
        },
        {
            "name": "Alice Tester",
            "email": "tester@example.com",
            "password": "Tester123!",
            "role": "Member",
        },
    ]

    created_users = {}
    for user_data in sample_users_data:
        # Check if user already exists
        existing = db.query(User).filter(User.email == user_data["email"]).first()
        if existing:
            created_users[user_data["name"]] = existing
            print(f"  User '{user_data['name']}' already exists")
            continue

        # Create user
        user = User(
            name=user_data["name"],
            email=user_data["email"],
            hashed_password=hash_password(user_data["password"]),
        )

        # Assign role
        if user_data["role"] in roles:
            user.roles.append(roles[user_data["role"]])

        db.add(user)
        db.flush()
        created_users[user_data["name"]] = user
        print(
            f"  Created user: {user_data['name']} ({user_data['email']}) - Role: {user_data['role']}"
        )

    db.commit()
    return created_users


def create_sample_tasks(db: Session, users: dict):
    """Create sample tasks for testing and demonstration."""
    # Get admin user
    admin = db.query(User).filter(User.email == "admin@example.com").first()
    manager = users.get("Jane Manager")
    developer = users.get("Bob Developer")
    tester = users.get("Alice Tester")

    sample_tasks_data = [
        {
            "title": "Implement authentication system",
            "description": "Add JWT-based authentication with role-based access control",
            "status": TaskStatus.DONE,
            "created_by": admin,
            "assigned_to": None,
        },
        {
            "title": "Design database schema",
            "description": "Create ERD for all models and relationships",
            "status": TaskStatus.DONE,
            "created_by": admin,
            "assigned_to": manager,
        },
        {
            "title": "Implement task management API",
            "description": "Create CRUD endpoints for tasks with JSON:API compliance",
            "status": TaskStatus.IN_PROGRESS,
            "created_by": manager,
            "assigned_to": developer,
        },
        {
            "title": "Write unit tests",
            "description": "Achieve 80%+ test coverage for all modules",
            "status": TaskStatus.IN_PROGRESS,
            "created_by": manager,
            "assigned_to": tester,
        },
        {
            "title": "Fix authentication bug",
            "description": "Users can't login with special characters in password",
            "status": TaskStatus.TODO,
            "created_by": manager,
            "assigned_to": developer,
        },
        {
            "title": "Add pagination to user list",
            "description": "Implement JSON:API pagination for /users endpoint",
            "status": TaskStatus.TODO,
            "created_by": manager,
            "assigned_to": developer,
        },
        {
            "title": "Update documentation",
            "description": "Add API examples and usage guide to README",
            "status": TaskStatus.TODO,
            "created_by": manager,
            "assigned_to": None,
        },
        {
            "title": "Setup CI/CD pipeline",
            "description": "Configure GitHub Actions for automated testing and deployment",
            "status": TaskStatus.TODO,
            "created_by": admin,
            "assigned_to": None,
        },
        {
            "title": "Optimize database queries",
            "description": "Add indexes and optimize slow queries",
            "status": TaskStatus.IN_PROGRESS,
            "created_by": manager,
            "assigned_to": developer,
        },
        {
            "title": "Implement task filters",
            "description": "Add filtering by status, assignee, and date range",
            "status": TaskStatus.DONE,
            "created_by": manager,
            "assigned_to": developer,
        },
        {
            "title": "Review security practices",
            "description": "Audit code for OWASP Top 10 vulnerabilities",
            "status": TaskStatus.TODO,
            "created_by": admin,
            "assigned_to": manager,
        },
        {
            "title": "Add email notifications",
            "description": "Send email when task is assigned or status changes",
            "status": TaskStatus.TODO,
            "created_by": manager,
            "assigned_to": None,
        },
        {
            "title": "Implement task comments",
            "description": "Allow users to add comments and discussions to tasks",
            "status": TaskStatus.CANCELLED,
            "created_by": manager,
            "assigned_to": None,
        },
        {
            "title": "Create admin dashboard",
            "description": "Build dashboard with task statistics and charts",
            "status": TaskStatus.TODO,
            "created_by": admin,
            "assigned_to": developer,
        },
        {
            "title": "Performance testing",
            "description": "Load test API with 1000 concurrent requests",
            "status": TaskStatus.TODO,
            "created_by": manager,
            "assigned_to": tester,
        },
    ]

    created_tasks = []
    for task_data in sample_tasks_data:
        # Check if task already exists (by title)
        existing = db.query(Task).filter(Task.title == task_data["title"]).first()
        if existing:
            print(f"  Task '{task_data['title'][:50]}...' already exists")
            continue

        # Generate slug
        slug = generate_slug(task_data["title"], db)

        # Create task
        task = Task(
            title=task_data["title"],
            slug=slug,
            description=task_data["description"],
            status=task_data["status"],
            created_by=task_data["created_by"].id if task_data["created_by"] else None,
            assigned_to=(
                task_data["assigned_to"].id if task_data["assigned_to"] else None
            ),
        )

        db.add(task)
        created_tasks.append(task)

        assignee_name = (
            task_data["assigned_to"].name if task_data["assigned_to"] else "Unassigned"
        )
        print(
            f"  Created task: {task_data['title'][:50]} - Status: {task_data['status'].value} - Assigned to: {assignee_name}"
        )

    db.commit()
    return created_tasks


def seed_database():
    """Main function to seed the database."""
    print("Starting database seeding...")

    # Create database session
    db = SessionLocal()

    try:
        # Create tables if they don't exist (backup, migrations should handle this)
        # Base.metadata.create_all(bind=engine)

        print("\n1. Creating permissions...")
        permissions = create_permissions(db)

        print("\n2. Creating roles...")
        roles = create_roles(db, permissions)

        print("\n3. Creating admin user...")
        admin_user = create_admin_user(db, roles)

        print("\n4. Creating sample users...")
        sample_users = create_sample_users(db, roles)

        print("\n5. Creating sample tasks...")
        sample_tasks = create_sample_tasks(db, sample_users)

        print("\n" + "=" * 60)
        print("Database seeding completed successfully!")
        print("=" * 60)
        print(f"\nDefault roles created: {', '.join(roles.keys())}")
        print(f"Default permissions created: {', '.join(permissions.keys())}")
        print(f"Sample users created: {len(sample_users)}")
        print(f"Sample tasks created: {len(sample_tasks)}")
        print(f"\nTest credentials:")
        print(f"  Admin:     admin@example.com / Admin123!")
        print(f"  Manager:   manager@example.com / Manager123!")
        print(f"  Developer: developer@example.com / Developer123!")
        print(f"  Tester:    tester@example.com / Tester123!")
        print(f"\nYou can now start the application with:")
        print(f"  uvicorn app.main:app --reload")
        print("=" * 60)

    except Exception as e:
        print(f"\nError during seeding: {e}")
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
