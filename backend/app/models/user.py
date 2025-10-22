"""
User model - represents users in the system.
"""

from sqlalchemy import TIMESTAMP, Column, ForeignKey, Integer, String, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base

# Many-to-many association table: users <-> roles
user_roles = Table(
    "user_roles",
    Base.metadata,
    Column(
        "user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    ),
    Column(
        "role_id", Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True
    ),
    Column("assigned_at", TIMESTAMP, server_default=func.current_timestamp()),
)


class User(Base):
    """
    User model.

    Attributes:
        id: Primary key
        name: User's full name
        email: Unique email address
        hashed_password: Bcrypt hashed password
        created_at: Timestamp when user was created
        updated_at: Timestamp when user was last updated
        roles: Many-to-many relationship with Role
        created_tasks: One-to-many relationship with Task (created tasks)
        assigned_tasks: One-to-many relationship with Task (assigned tasks)
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    # Relationships
    roles = relationship(
        "Role", secondary=user_roles, back_populates="users", lazy="joined"
    )

    created_tasks = relationship(
        "Task",
        foreign_keys="Task.created_by",
        back_populates="creator",
        cascade="all, delete-orphan",
    )

    assigned_tasks = relationship(
        "Task", foreign_keys="Task.assigned_to", back_populates="assignee"
    )

    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', name='{self.name}')>"
