"""
Task model - represents tasks in the system.
"""

import enum

from sqlalchemy import (TIMESTAMP, Column, Enum, ForeignKey, Integer, String,
                        Text)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base


class TaskStatus(str, enum.Enum):
    """Task status enumeration."""

    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


class Task(Base):
    """
    Task model.

    Attributes:
        id: Primary key
        title: Task title (max 200 chars)
        slug: URL-friendly unique identifier
        description: Task description (text field)
        status: Task status (todo, in_progress, done, cancelled)
        created_by: Foreign key to User (creator)
        assigned_to: Foreign key to User (assignee) - nullable
        created_at: Timestamp when task was created
        updated_at: Timestamp when task was last updated
        creator: Many-to-one relationship with User (creator)
        assignee: Many-to-one relationship with User (assignee)
    """

    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(200), nullable=False)
    slug = Column(String(220), unique=True, nullable=False, index=True)
    description = Column(Text)
    status = Column(
        Enum(TaskStatus), default=TaskStatus.TODO, nullable=False, index=True
    )
    created_by = Column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    assigned_to = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp(), index=True)
    updated_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )

    # Relationships
    creator = relationship(
        "User", foreign_keys=[created_by], back_populates="created_tasks"
    )

    assignee = relationship(
        "User", foreign_keys=[assigned_to], back_populates="assigned_tasks"
    )

    def __repr__(self):
        return (
            f"<Task(id={self.id}, title='{self.title}', status='{self.status.value}')>"
        )
