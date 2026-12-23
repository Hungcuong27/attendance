from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from attendance.adapters.db import Base


class EmployeeRow(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class FaceTemplateRow(Base):
    __tablename__ = "face_templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"), index=True
    )
    model: Mapped[str] = mapped_column(String(100))
    plain: Mapped[bytes] = mapped_column(LargeBinary)  # 512 little-endian float32
    masked: Mapped[bytes] = mapped_column(LargeBinary)


class LearnedTemplateRow(Base):
    """Vectors taken from successful check-ins. Observed only, not used for matching."""

    __tablename__ = "learned_templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"), index=True
    )
    model: Mapped[str] = mapped_column(String(100))
    vector: Mapped[bytes] = mapped_column(LargeBinary)
    learned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class LearningObservationRow(Base):
    __tablename__ = "learning_observations"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    outcome: Mapped[str] = mapped_column(String(20))
    anchor_score: Mapped[float]
    learned_score: Mapped[float | None]
    would_accept: Mapped[bool]


class CheckInRow(Base):
    __tablename__ = "check_ins"
    __table_args__ = (Index("ix_check_ins_employee_time", "employee_id", "occurred_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    latitude: Mapped[float]
    longitude: Mapped[float]
    score: Mapped[float]
    liveness: Mapped[float]
