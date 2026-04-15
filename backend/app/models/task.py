from datetime import datetime, date
from sqlalchemy import String, Text, Enum, Date, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base

class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Enum("pending", "in_progress", "completed", name="task_status"), default="pending")
    priority: Mapped[str] = mapped_column(Enum("low", "medium", "high", "urgent", name="task_priority"), default="medium")
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
