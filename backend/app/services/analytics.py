from datetime import datetime, timedelta, timezone
from statistics import mean
from typing import Any

from sqlalchemy.orm import Session, selectinload

from app.models.body_language import BodyLanguageSession
from app.models.interview import InterviewAnswer, InterviewQuestion, InterviewSession
from app.models.report import CareerRecommendation, LearningPlan, PerformanceMetric, PerformanceReport
from app.models.resume import Resume
from app.models.user import User
from app.models.voice import VoiceRecording, VoiceSession, VoiceTranscript
from app.services.analytics_ai import generate_insights


def _avg(values: list[float]) -> float:
    return round(mean(values), 1) if values else 0.0


def load_interview(db: Session, interview_id: int, user: User) -> InterviewSession:
    return db.query(InterviewSession).options(selectinload(InterviewSession.questions).selectinload(InterviewQuestion.answer).selectinload(InterviewAnswer.feedback), selectinload(InterviewSession.resume).selectinload(Resume.analysis), selectinload(InterviewSession.body_language_sessions).selectinload(BodyLanguageSession.summary), selectinload(InterviewSession.voice_sessions).selectinload(VoiceSession.recordings).selectinload(VoiceRecording.transcript)).filter(InterviewSession.id == interview_id, InterviewSession.user_id == user.id).first()


def calculate_scores(interview: InterviewSession) -> dict[str, float]:
    feedback = [q.answer.feedback for q in interview.questions if q.answer and q.answer.feedback]
    resume_score = float(interview.resume.analysis.resume_score or 0) if interview.resume.analysis else 0.0
    interview_score = float(interview.overall_score or 0)
    technical = _avg([float(f.technical_accuracy or f.score) for f in feedback])
    communication = _avg([float(f.communication_score or f.score) for f in feedback])
    confidence_feedback = _avg([float(f.confidence_score or f.score) for f in feedback])
    body = next((s.summary for s in reversed(interview.body_language_sessions) if s.summary), None)
    body_score = float(body.overall_score if body else 0)
    confidence = _avg([confidence_feedback, float(body.average_confidence)]) if body and confidence_feedback else (float(body.average_confidence) if body else confidence_feedback)
    voice_words: list[float] = []
    for voice_session in interview.voice_sessions:
        for recording in voice_session.recordings:
            if recording.transcript and recording.duration_seconds and recording.duration_seconds > 0:
                voice_words.append(len(recording.transcript.transcript.split()) / recording.duration_seconds * 60)
    voice_clarity = _avg([min(100, max(0, 100 - abs(words - 130) * 0.45)) for words in voice_words])
    overall = round(interview_score * 0.35 + resume_score * 0.15 + technical * 0.15 + communication * 0.15 + body_score * 0.1 + confidence * 0.1, 1)
    return {"overall": overall, "interview": interview_score, "resume": resume_score, "technical": technical, "communication": communication, "body_language": body_score, "confidence": round(confidence, 1), "voice_clarity": voice_clarity, "eye_contact": float(body.average_eye_contact if body else 0), "posture": float(body.average_posture if body else 0), "attention": float(body.average_attention if body else 0), "smile": float(body.average_smile if body else 0), "blink_rate": float(body.average_blink_rate if body else 0)}


def default_insights(scores: dict[str, float], interview: InterviewSession) -> dict[str, Any]:
    strengths = ["Resume coverage" if scores["resume"] >= 70 else "Interview participation", "Technical foundations" if scores["technical"] >= 70 else "Willingness to practice"]
    weaknesses = []
    if scores["communication"] < 70: weaknesses.append("Communication structure and clarity")
    if scores["body_language"] and scores["body_language"] < 70: weaknesses.append("Body-language consistency")
    if scores["confidence"] < 70: weaknesses.append("Confidence under interview pressure")
    if not weaknesses: weaknesses.append("Continue increasing answer depth")
    return {"summary": f"Your current performance for {interview.role} is {scores['overall']}/100. Focus on the highest-impact improvement areas below.", "strengths": strengths, "weaknesses": weaknesses, "recommendations": [{"recommendation": f"Practice two {interview.role} answers using a concise situation, action, and result structure.", "priority": "high", "category": "communication"}, {"recommendation": "Review missed technical concepts and explain one solution aloud each day.", "priority": "medium", "category": "technical"}], "roles": [interview.role, "Associate Software Engineer"], "industries": ["Technology", "SaaS"], "salary_range": "Varies by location and experience", "certifications": ["Cloud fundamentals certification"], "technologies": ["Python", "SQL", "Testing fundamentals"], "projects": ["Build a production-style project with tests and documentation"], "learning_plan": [{"title": "Structure stronger interview answers", "description": "Practice concise, measurable responses and review them after each session.", "estimated_hours": 8, "difficulty": "Beginner", "resources": ["STAR response templates", "Recorded practice sessions"], "outcome": "Clearer and more complete answers"}, {"title": "Deepen role-specific technical skills", "description": "Solve progressively harder problems related to the target role.", "estimated_hours": 20, "difficulty": "Intermediate", "resources": ["Coding exercises", "System design notes"], "outcome": "Improved technical accuracy"}], "next_steps": ["Complete another practice interview", "Review the lowest-scoring answer"]}


def create_report(db: Session, interview: InterviewSession, user: User, use_ai: bool = True) -> PerformanceReport:
    scores = calculate_scores(interview)
    existing = db.query(PerformanceReport).filter(PerformanceReport.interview_session_id == interview.id, PerformanceReport.user_id == user.id).first()
    if existing:
        db.delete(existing); db.flush()
    report = PerformanceReport(user_id=user.id, interview_session_id=interview.id, resume_id=interview.resume_id, overall_score=scores["overall"], technical_score=scores["technical"], communication_score=scores["communication"], body_language_score=scores["body_language"], confidence_score=scores["confidence"], resume_score=scores["resume"])
    report.metrics = [PerformanceMetric(metric_name=name.replace("_", " ").title(), metric_value=value, metric_category="overall" if name in {"overall", "interview", "resume"} else "behavioral" if name in {"body_language", "eye_contact", "posture", "attention", "smile", "blink_rate"} else "communication" if name == "voice_clarity" else "technical") for name, value in scores.items()]
    try: insights = generate_insights(interview, scores) if use_ai else default_insights(scores, interview)
    except Exception: insights = default_insights(scores, interview)
    report.recommendations = [CareerRecommendation(recommendation=item["recommendation"], priority=item.get("priority", "medium"), category=item.get("category", "career")) for item in insights.get("recommendations", [])]
    for category, value in [("summary", insights.get("summary")), ("strength", "; ".join(insights.get("strengths", []))), ("weakness", "; ".join(insights.get("weaknesses", []))), ("salary", insights.get("salary_range"))]:
        if value:
            report.recommendations.append(CareerRecommendation(recommendation=str(value), priority="low" if category in {"summary", "salary"} else "medium", category=category))
    for category, values in [("career", insights.get("roles", [])), ("industry", insights.get("industries", [])), ("certification", insights.get("certifications", [])), ("technology", insights.get("technologies", [])), ("project", insights.get("projects", [])), ("next_step", insights.get("next_steps", []))]:
        for value in values: report.recommendations.append(CareerRecommendation(recommendation=str(value), priority="medium", category=category))
    report.learning_plans = [LearningPlan(title=item["title"], description=item["description"], estimated_hours=float(item.get("estimated_hours", 0)), status="planned", details={"difficulty": item.get("difficulty"), "resources": item.get("resources", []), "expected_outcome": item.get("outcome", "")}) for item in insights.get("learning_plan", [])]
    db.add(report); db.commit(); db.refresh(report); return report


def report_dict(report: PerformanceReport) -> dict[str, Any]:
    return {"id": report.id, "interview_session_id": report.interview_session_id, "resume_id": report.resume_id, "scores": {"overall": report.overall_score, "technical": report.technical_score, "communication": report.communication_score, "body_language": report.body_language_score, "confidence": report.confidence_score, "resume": report.resume_score}, "created_at": report.created_at.isoformat() if report.created_at else None, "metrics": [{"name": m.metric_name, "value": m.metric_value, "category": m.metric_category} for m in report.metrics], "recommendations": [{"text": r.recommendation, "priority": r.priority, "category": r.category} for r in report.recommendations], "learning_plan": [{"title": p.title, "description": p.description, "estimated_hours": p.estimated_hours, "status": p.status, "details": p.details} for p in report.learning_plans]}
