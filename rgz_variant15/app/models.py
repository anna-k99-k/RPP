import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Application(Base):
    __tablename__ = "applications"

    __table_args__ = (
        CheckConstraint(
            "status IN ('submitted', 'on_check', 'needs_revision', "
            "'ready_for_decision', 'awaiting_original', "
            "'enrolled', 'rejected', 'withdrawn', 'expired')",
            name="check_application_status",
        ),
        CheckConstraint(
            "docs_check IN ('pending', 'approved', 'rejected')",
            name="check_docs_check",
        ),
        CheckConstraint(
            "score_check IN ('pending', 'approved', 'rejected')",
            name="check_score_check",
        ),
        CheckConstraint(
            "total_score >= 0",
            name="check_total_score",
        ),
        Index("ix_applications_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="submitted",
    )

    applicant_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    phone: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    program_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    total_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    docs_check: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
    )

    score_check: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
    )

    original_submitted: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    revision_deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    original_deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    rejection_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class ApplicationHistory(Base):
    __tablename__ = "application_history"

    __table_args__ = (
        Index(
            "ix_application_history_application_id",
            "application_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    application_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("applications.id"),
        nullable=False,
    )

    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    from_status: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    to_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    actor_role: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    actor: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    comment: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
