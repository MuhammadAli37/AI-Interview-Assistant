from datetime import datetime
from typing import Any
from pydantic import BaseModel, ConfigDict, Field


class ReportGenerate(BaseModel):
    interview_session_id: int
    ai_recommendations: bool = True


class PerformanceMetricOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    metric_name: str
    metric_value: float
    metric_category: str


class CareerRecommendationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    recommendation: str
    priority: str
    category: str


class LearningPlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    estimated_hours: float
    status: str
    details: dict[str, Any] | None


class PerformanceReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    interview_session_id: int
    resume_id: int
    overall_score: float
    technical_score: float
    communication_score: float
    body_language_score: float
    confidence_score: float
    resume_score: float
    created_at: datetime
    metrics: list[PerformanceMetricOut] = Field(default_factory=list)
    recommendations: list[CareerRecommendationOut] = Field(default_factory=list)
    learning_plans: list[LearningPlanOut] = Field(default_factory=list)


class AnalyticsOverview(BaseModel):
    latest_report: PerformanceReportOut | None
    totals: dict[str, Any]
    trend: list[dict[str, Any]]
    skill_distribution: list[dict[str, Any]]
    recent_reports: list[PerformanceReportOut]


class HistoryPage(BaseModel):
    items: list[PerformanceReportOut]
    total: int
    page: int
    page_size: int
