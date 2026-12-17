from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class BodyLanguageStart(BaseModel):
    interview_session_id: int


class BodyLanguageStop(BaseModel):
    session_id: int


class BodyLanguageFrameIn(BaseModel):
    session_id: int
    image: str = Field(min_length=20, max_length=6_000_000)
    timestamp: datetime | None = None


class BodyLanguageFrameOut(BaseModel):
    id: int
    session_id: int
    timestamp: datetime
    eye_contact: float
    posture: float
    head_pose: dict[str, Any] | None
    smile: float
    blink_rate: float
    attention: float
    confidence: float
    face_visible: bool
    hands_visible: bool
    face_box: dict[str, float] | None = None
    face_landmarks: list[dict[str, float]] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    multiple_faces: bool = False


class BodyLanguageSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    session_id: int
    average_eye_contact: float
    average_posture: float
    average_attention: float
    average_confidence: float
    average_smile: float
    average_blink_rate: float
    overall_score: float


class BodyLanguageSessionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    interview_session_id: int
    started_at: datetime
    completed_at: datetime | None
    average_score: float | None
