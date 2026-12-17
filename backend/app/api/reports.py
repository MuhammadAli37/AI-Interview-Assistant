from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, selectinload

from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.report import CareerRecommendation, LearningPlan, PerformanceReport
from app.models.resume import ResumeSkill
from app.models.interview import InterviewSession
from app.models.user import User
from app.schemas.report import AnalyticsOverview, CareerRecommendationOut, HistoryPage, LearningPlanOut, PerformanceReportOut, ReportGenerate
from app.services.analytics import create_report, load_interview
from app.services.report_exports import csv_bytes, pdf_bytes

router = APIRouter(tags=["Analytics & Reports"])


def options():
    return (selectinload(PerformanceReport.metrics), selectinload(PerformanceReport.recommendations), selectinload(PerformanceReport.learning_plans))


def owned_report(db: Session, report_id: int, user: User) -> PerformanceReport:
    report = db.query(PerformanceReport).options(*options()).filter(PerformanceReport.id == report_id, PerformanceReport.user_id == user.id).first()
    if not report: raise HTTPException(404, "Performance report not found")
    return report


@router.get("/reports", response_model=list[PerformanceReportOut])
def list_reports(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(PerformanceReport).options(*options()).filter(PerformanceReport.user_id == user.id).order_by(PerformanceReport.created_at.desc()).all()


@router.post("/reports/generate", response_model=PerformanceReportOut, status_code=201)
def generate_report(payload: ReportGenerate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    interview = load_interview(db, payload.interview_session_id, user)
    if not interview: raise HTTPException(404, "Interview not found")
    if interview.status != "completed": raise HTTPException(409, "Complete the interview before generating a report")
    try: return create_report(db, interview, user, payload.ai_recommendations)
    except Exception as exc: db.rollback(); raise HTTPException(500, "Could not generate performance report") from exc


@router.get("/reports/{report_id}", response_model=PerformanceReportOut)
def get_report(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)): return owned_report(db, report_id, user)


@router.get("/analytics", response_model=AnalyticsOverview)
def analytics_overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    reports = db.query(PerformanceReport).options(*options()).filter(PerformanceReport.user_id == user.id).order_by(PerformanceReport.created_at.desc()).all()
    skill_rows = db.query(ResumeSkill.name, func.count(ResumeSkill.id)).join(ResumeSkill.resume).filter(ResumeSkill.resume.has(user_id=user.id)).group_by(ResumeSkill.name).order_by(func.count(ResumeSkill.id).desc()).limit(20).all()
    trend = [{"date": item.created_at.date().isoformat(), "overall": item.overall_score, "confidence": item.confidence_score, "communication": item.communication_score, "eye_contact": next((m.metric_value for m in item.metrics if m.metric_name.lower()=="eye contact"), 0)} for item in reversed(reports)]
    return {"latest_report": reports[0] if reports else None, "recent_reports": reports[:8], "totals": {"reports": len(reports), "average_score": round(sum(r.overall_score for r in reports)/len(reports),1) if reports else 0, "average_confidence": round(sum(r.confidence_score for r in reports)/len(reports),1) if reports else 0}, "trend": trend, "skill_distribution": [{"name": name, "value": count} for name, count in skill_rows]}


@router.get("/analytics/history", response_model=HistoryPage)
def analytics_history(search: str | None = None, role: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query=db.query(PerformanceReport).join(InterviewSession, PerformanceReport.interview_session_id==InterviewSession.id).filter(PerformanceReport.user_id==user.id)
    if search:
        term=f"%{search.lower()}%"; query=query.filter(InterviewSession.role.ilike(term))
    if role: query=query.filter(InterviewSession.role.ilike(f"%{role}%"))
    total=query.count(); items=query.options(*options()).order_by(PerformanceReport.created_at.desc()).offset((page-1)*page_size).limit(page_size).all()
    return {"items":items,"total":total,"page":page,"page_size":page_size}


@router.get("/career", response_model=list[CareerRecommendationOut])
def career_insights(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    report=db.query(PerformanceReport).options(selectinload(PerformanceReport.recommendations)).filter(PerformanceReport.user_id==user.id).order_by(PerformanceReport.created_at.desc()).first()
    return report.recommendations if report else []


@router.get("/learning", response_model=list[LearningPlanOut])
def learning_plan(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    report=db.query(PerformanceReport).options(selectinload(PerformanceReport.learning_plans)).filter(PerformanceReport.user_id==user.id).order_by(PerformanceReport.created_at.desc()).first()
    return report.learning_plans if report else []


@router.get("/export/pdf/{report_id}")
def export_pdf(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    try: content=pdf_bytes(owned_report(db,report_id,user))
    except HTTPException: raise
    except Exception as exc: raise HTTPException(503,str(exc)) from exc
    return Response(content=content, media_type="application/pdf", headers={"Content-Disposition":f'attachment; filename="performance-report-{report_id}.pdf"'})


@router.get("/export/csv/{report_id}")
def export_csv(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    content=csv_bytes(owned_report(db,report_id,user)); return Response(content=content, media_type="text/csv", headers={"Content-Disposition":f'attachment; filename="performance-report-{report_id}.csv"'})


@router.get("/export/json/{report_id}")
def export_json(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.analytics import report_dict
    return report_dict(owned_report(db,report_id,user))
