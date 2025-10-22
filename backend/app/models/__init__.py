"""
Models package - imports all SQLAlchemy models.
Import this module to register all models with SQLAlchemy metadata.
"""

from app.models.permission import Permission
from app.models.role import Role, role_permissions
from app.models.task import Task, TaskStatus
from app.models.user import User, user_roles

__all__ = [
    "User",
    "Role",
    "Permission",
    "Task",
    "TaskStatus",
    "user_roles",
    "role_permissions",
]
