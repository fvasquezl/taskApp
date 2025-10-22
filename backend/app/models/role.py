"""
Role model - represents roles in the RBAC system.
"""

from sqlalchemy import TIMESTAMP, Column, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base

# Many-to-many association table: roles <-> permissions
role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column(
        "role_id", Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True
    ),
    Column(
        "permission_id",
        Integer,
        ForeignKey("permissions.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("granted_at", TIMESTAMP, server_default=func.current_timestamp()),
)


class Role(Base):
    """
    Role model for RBAC (Role-Based Access Control).

    Attributes:
        id: Primary key
        name: Unique role name (e.g., 'Admin', 'Manager', 'Member')
        description: Description of the role
        created_at: Timestamp when role was created
        users: Many-to-many relationship with User
        permissions: Many-to-many relationship with Permission
    """

    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255))
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())

    # Relationships
    users = relationship("User", secondary="user_roles", back_populates="roles")

    permissions = relationship(
        "Permission", secondary=role_permissions, back_populates="roles", lazy="joined"
    )

    def __repr__(self):
        return f"<Role(id={self.id}, name='{self.name}')>"
