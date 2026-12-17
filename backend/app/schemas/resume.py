from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ResumeSkillOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    category: str


class ResumeAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    resume_id: int
    summary: str | None
    education: list[Any] | None
    experience: list[Any] | None
    projects: list[Any] | None
    skills: dict[str, Any] | None
    strengths: list[Any] | None
    weaknesses: list[Any] | None
    suggestions: list[Any] | None
    resume_score: int | None
    raw_ai_response: dict[str, Any] | None
    created_at: datetime


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    original_filename: str
    file_size: int
    file_type: str
    uploaded_at: datetime
    analysis_status: str
    skills: list[ResumeSkillOut] = Field(default_factory=list)
    analysis: ResumeAnalysisOut | None = None


class ResumeListOut(ResumeOut):
    pass
