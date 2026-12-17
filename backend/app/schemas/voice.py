from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class VoiceStart(BaseModel):
    interview_session_id: int
    voice_name: str = Field(default="alloy", pattern="^(alloy|ash|ballad|coral|echo|fable|onyx|nova|sage|shimmer|verse|marin|cedar)$")
    language: str = Field(default="en", min_length=2, max_length=12)


class VoiceRecordMeta(BaseModel):
    voice_session_id: int
    duration_seconds: int | None = Field(default=None, ge=0, le=86400)


class VoiceTranscribeRequest(BaseModel):
    recording_id: int
    language: str | None = Field(default=None, min_length=2, max_length=12)


class VoiceReplayRequest(BaseModel):
    voice_session_id: int
    question_id: int
    voice_name: str | None = Field(default=None, pattern="^(alloy|ash|ballad|coral|echo|fable|onyx|nova|sage|shimmer|verse|marin|cedar)$")
    speed: float = Field(default=1.0, ge=0.25, le=4.0)


class VoiceSubmitRequest(BaseModel):
    voice_session_id: int
    transcript_id: int
    question_id: int
    edited_transcript: str | None = Field(default=None, max_length=12000)
    duration_seconds: int | None = Field(default=None, ge=0, le=86400)


class VoiceTranscriptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    recording_id: int
    transcript: str
    confidence: float | None
    edited: bool
    created_at: datetime


class VoiceRecordingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    voice_session_id: int
    audio_path: str
    duration_seconds: int | None
    created_at: datetime
    transcript: VoiceTranscriptOut | None = None


class VoiceSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    interview_session_id: int
    voice_name: str
    language: str
    status: str
    started_at: datetime
    completed_at: datetime | None
    recordings: list[VoiceRecordingOut] = Field(default_factory=list)
