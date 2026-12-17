from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class BodyLanguageSession(Base):
    __tablename__ = "body_language_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    interview_session_id: Mapped[int] = mapped_column(ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    average_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    interview_session = relationship("InterviewSession", back_populates="body_language_sessions")
    frames = relationship("BodyLanguageFrame", back_populates="session", cascade="all, delete-orphan", order_by="BodyLanguageFrame.timestamp")
    summary = relationship("BodyLanguageSummary", back_populates="session", uselist=False, cascade="all, delete-orphan")


class BodyLanguageFrame(Base):
    __tablename__ = "body_language_frames"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("body_language_sessions.id", ondelete="CASCADE"), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    eye_contact: Mapped[float] = mapped_column(Float, default=0)
    posture: Mapped[float] = mapped_column(Float, default=0)
    head_pose: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    smile: Mapped[float] = mapped_column(Float, default=0)
    blink_rate: Mapped[float] = mapped_column(Float, default=0)
    attention: Mapped[float] = mapped_column(Float, default=0)
    confidence: Mapped[float] = mapped_column(Float, default=0)
    face_visible: Mapped[bool] = mapped_column(Boolean, default=False)
    hands_visible: Mapped[bool] = mapped_column(Boolean, default=False)

    session = relationship("BodyLanguageSession", back_populates="frames")


class BodyLanguageSummary(Base):
    __tablename__ = "body_language_summaries"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("body_language_sessions.id", ondelete="CASCADE"), unique=True, index=True)
    average_eye_contact: Mapped[float] = mapped_column(Float, default=0)
    average_posture: Mapped[float] = mapped_column(Float, default=0)
    average_attention: Mapped[float] = mapped_column(Float, default=0)
    average_confidence: Mapped[float] = mapped_column(Float, default=0)
    average_smile: Mapped[float] = mapped_column(Float, default=0)
    average_blink_rate: Mapped[float] = mapped_column(Float, default=0)
    overall_score: Mapped[float] = mapped_column(Float, default=0)

    session = relationship("BodyLanguageSession", back_populates="summary")
