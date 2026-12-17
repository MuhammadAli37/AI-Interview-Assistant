import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload
from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.interview import InterviewAnswer, InterviewFeedback, InterviewQuestion, InterviewSession
from app.models.resume import Resume
from app.models.user import User
from app.schemas.interview import AnswerCreate, AnswerOut, InterviewCreate, InterviewListOut, InterviewOut
from app.services.interview_ai import InterviewAIError, evaluate_answer, generate_questions

router = APIRouter(prefix="/interviews", tags=["Interviews"])
ALLOWED_COUNTS = {5, 10, 15, 20}

def _options():
    return (selectinload(InterviewSession.questions).selectinload(InterviewQuestion.answer).selectinload(InterviewAnswer.feedback),)

def owned_session(db: Session, session_id: int, user: User) -> InterviewSession:
    item = db.query(InterviewSession).options(*_options()).filter(InterviewSession.id == session_id, InterviewSession.user_id == user.id).first()
    if not item: raise HTTPException(404, "Interview not found")
    return item

def resume_context(resume: Resume) -> str:
    if not resume.analysis: raise HTTPException(409, "Analyze the selected resume before starting an interview")
    return json.dumps(resume.analysis.raw_ai_response or {"summary": resume.analysis.summary, "skills": resume.analysis.skills, "experience": resume.analysis.experience, "projects": resume.analysis.projects}, ensure_ascii=False)[:30000]

@router.post("/create", response_model=InterviewOut, status_code=status.HTTP_201_CREATED)
def create_interview(payload: InterviewCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if payload.question_count not in ALLOWED_COUNTS: raise HTTPException(422, "Question count must be 5, 10, 15, or 20")
    resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == user.id).first()
    if not resume: raise HTTPException(404, "Resume not found")
    context = resume_context(resume)
    try: generated = generate_questions(context, payload.role, payload.difficulty, payload.question_count)
    except InterviewAIError as exc: raise HTTPException(503, str(exc)) from exc
    item = InterviewSession(user_id=user.id, resume_id=resume.id, role=payload.role.strip(), difficulty=payload.difficulty, status="created")
    item.questions = [InterviewQuestion(question=q["question"].strip(), category=q.get("category", "General HR"), difficulty=q.get("difficulty", payload.difficulty), order_number=i + 1) for i, q in enumerate(generated)]
    db.add(item)
    try: db.commit(); db.refresh(item)
    except Exception as exc: db.rollback(); raise HTTPException(500, "Could not create interview") from exc
    return owned_session(db, item.id, user)

@router.get("", response_model=list[InterviewListOut])
def list_interviews(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(InterviewSession).options(*_options()).filter(InterviewSession.user_id == user.id).order_by(InterviewSession.id.desc()).all()

@router.get("/{session_id}", response_model=InterviewOut)
def get_interview(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)): return owned_session(db, session_id, user)

@router.post("/{session_id}/start", response_model=InterviewOut)
def start_interview(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = owned_session(db, session_id, user)
    if item.status == "completed": raise HTTPException(409, "This interview is already completed")
    if item.status == "created": item.status = "active"; item.started_at = datetime.now(timezone.utc); db.commit()
    return owned_session(db, session_id, user)

@router.post("/{session_id}/answer", response_model=AnswerOut)
def answer_interview(session_id: int, payload: AnswerCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = owned_session(db, session_id, user)
    if item.status != "active": raise HTTPException(409, "Start an active interview before answering")
    question = next((q for q in item.questions if q.id == payload.question_id), None)
    if not question: raise HTTPException(404, "Question not found in this interview")
    if question.answer: raise HTTPException(409, "This question has already been answered")
    context = resume_context(item.resume)
    try: result = evaluate_answer(question.question, question.category, item.role, payload.answer.strip(), context)
    except InterviewAIError as exc: raise HTTPException(503, str(exc)) from exc
    answer = InterviewAnswer(question_id=question.id, answer=payload.answer.strip(), duration_seconds=payload.duration_seconds)
    answer.feedback = InterviewFeedback(score=max(0, min(100, int(result.get("score", 0)))), strengths=result.get("strengths", []), weaknesses=result.get("weaknesses", []), improvements=result.get("improvements", []), ideal_answer=result.get("ideal_answer"), technical_accuracy=result.get("technical_accuracy"), communication_score=result.get("communication_score"), confidence_score=result.get("confidence_score"), detailed_feedback=result.get("detailed_feedback"))
    db.add(answer)
    try: db.commit(); db.refresh(answer)
    except Exception as exc: db.rollback(); raise HTTPException(500, "Could not save answer") from exc
    return answer

@router.post("/{session_id}/finish", response_model=InterviewOut)
def finish_interview(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = owned_session(db, session_id, user)
    if item.status not in {"active", "created"}: raise HTTPException(409, "This interview is already completed")
    scores = [q.answer.feedback.score for q in item.questions if q.answer and q.answer.feedback]
    item.status = "completed"; item.completed_at = datetime.now(timezone.utc); item.overall_score = round(sum(scores) / len(scores)) if scores else 0
    from app.models.voice import VoiceSession
    db.query(VoiceSession).filter(VoiceSession.interview_session_id == item.id, VoiceSession.status == "active").update({"status": "completed", "completed_at": item.completed_at})
    from app.models.body_language import BodyLanguageFrame, BodyLanguageSession, BodyLanguageSummary
    for body_session in db.query(BodyLanguageSession).filter(BodyLanguageSession.interview_session_id == item.id, BodyLanguageSession.completed_at.is_(None)).all():
        frames = db.query(BodyLanguageFrame).filter(BodyLanguageFrame.session_id == body_session.id).all()
        if frames:
            averages = {key: sum(getattr(frame, key) for frame in frames) / len(frames) for key in ["eye_contact", "posture", "attention", "confidence", "smile", "blink_rate"]}
            body_session.completed_at = item.completed_at; body_session.average_score = round((averages["eye_contact"] + averages["posture"] + averages["attention"] + averages["confidence"]) / 4, 1)
            summary = body_session.summary or BodyLanguageSummary(session_id=body_session.id)
            summary.average_eye_contact=round(averages["eye_contact"],1); summary.average_posture=round(averages["posture"],1); summary.average_attention=round(averages["attention"],1); summary.average_confidence=round(averages["confidence"],1); summary.average_smile=round(averages["smile"],1); summary.average_blink_rate=round(averages["blink_rate"],1); summary.overall_score=body_session.average_score
            db.add(summary)
    db.commit(); return owned_session(db, session_id, user)

@router.get("/{session_id}/results", response_model=InterviewOut)
def interview_results(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = owned_session(db, session_id, user)
    if item.status != "completed": raise HTTPException(409, "Finish the interview before viewing results")
    return item

@router.delete("/{session_id}", status_code=204)
def delete_interview(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = owned_session(db, session_id, user); db.delete(item); db.commit()
