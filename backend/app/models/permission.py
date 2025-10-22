"""
Permission model - represents permissions in the RBAC system.
"""

from sqlalchemy import TIMESTAMP, Column, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class Permission(Base):
    """
    Permission model for RBAC (Role-Based Access Control).

    Attributes:
        id: Primary key
        name: Unique permission name (e.g., 'create_tasks', 'assign_tasks')
        description: Description of the permission
        created_at: Timestamp when permission was created
        roles: Many-to-many relationship with Role
    """

    __tablename__ = "permissions"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255))
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())

    # Relationships
    roles = relationship(
        "Role", secondary="role_permissions", back_populates="permissions"
    )

    def __repr__(self):
        return f"<Permission(id={self.id}, name='{self.name}')>"
