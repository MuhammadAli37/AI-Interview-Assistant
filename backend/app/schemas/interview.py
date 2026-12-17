from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field

class InterviewCreate(BaseModel):
    resume_id: int
    role: str = Field(min_length=2, max_length=160)
    difficulty: str = Field(pattern="^(easy|medium|hard)$")
    question_count: int = Field(default=5, ge=5, le=20)

class FeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    score: int
    strengths: list[Any] | None
    weaknesses: list[Any] | None
    improvements: list[Any] | None
    ideal_answer: str | None
    technical_accuracy: int | None
    communication_score: int | None
    confidence_score: int | None
    detailed_feedback: str | None

class AnswerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    answer: str
    duration_seconds: int | None
    submitted_at: datetime
    feedback: FeedbackOut | None = None

class AnswerCreate(BaseModel):
    question_id: int
    answer: str = Field(min_length=1, max_length=12000)
    duration_seconds: int | None = Field(default=None, ge=0, le=86400)

class QuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    question: str
    category: str
    difficulty: str
    order_number: int
    answer: AnswerOut | None = None

class InterviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    resume_id: int
    role: str
    difficulty: str
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    overall_score: int | None
    questions: list[QuestionOut] = Field(default_factory=list)

class InterviewListOut(InterviewOut):
    pass
