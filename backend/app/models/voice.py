from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class VoiceSession(Base):
    __tablename__ = "voice_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    interview_session_id: Mapped[int] = mapped_column(ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True)
    voice_name: Mapped[str] = mapped_column(String(40), default="alloy")
    language: Mapped[str] = mapped_column(String(12), default="en")
    status: Mapped[str] = mapped_column(String(30), default="active", index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    interview_session = relationship("InterviewSession", back_populates="voice_sessions")
    recordings = relationship("VoiceRecording", back_populates="voice_session", cascade="all, delete-orphan")


class VoiceRecording(Base):
    __tablename__ = "voice_recordings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    voice_session_id: Mapped[int] = mapped_column(ForeignKey("voice_sessions.id", ondelete="CASCADE"), index=True)
    audio_path: Mapped[str] = mapped_column(String(500))
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    voice_session = relationship("VoiceSession", back_populates="recordings")
    transcript = relationship("VoiceTranscript", back_populates="recording", uselist=False, cascade="all, delete-orphan")


class VoiceTranscript(Base):
    __tablename__ = "voice_transcripts"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    recording_id: Mapped[int] = mapped_column(ForeignKey("voice_recordings.id", ondelete="CASCADE"), unique=True, index=True)
    transcript: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    edited: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    recording = relationship("VoiceRecording", back_populates="transcript")
