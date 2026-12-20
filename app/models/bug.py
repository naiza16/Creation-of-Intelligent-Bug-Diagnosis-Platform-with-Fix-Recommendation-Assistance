

# File: app/models/bug.py

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Bug(Base):
    __tablename__ = "bugs"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    stack_trace: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    logs: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    environment: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    severity: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    priority: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
    )

    component: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    detected_language: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    analysis_result: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )
