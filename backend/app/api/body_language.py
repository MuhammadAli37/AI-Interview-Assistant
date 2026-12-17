import base64
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.body_language import BodyLanguageFrame, BodyLanguageSession, BodyLanguageSummary
from app.models.interview import InterviewSession
from app.models.user import User
from app.schemas.body_language import BodyLanguageFrameIn, BodyLanguageFrameOut, BodyLanguageSessionOut, BodyLanguageStart, BodyLanguageStop, BodyLanguageSummaryOut
from app.services.body_language import BodyLanguageError, analyze_frame

router = APIRouter(prefix="/body-language", tags=["Body Language"])


def owned_session(db: Session, session_id: int, user: User) -> BodyLanguageSession:
    item = db.query(BodyLanguageSession).join(InterviewSession, BodyLanguageSession.interview_session_id == InterviewSession.id).filter(BodyLanguageSession.id == session_id, InterviewSession.user_id == user.id).first()
    if not item:
        raise HTTPException(404, "Body-language session not found")
    return item


def decode_image(value: str) -> bytes:
    try:
        encoded = value.split(",", 1)[1] if "," in value else value
        data = base64.b64decode(encoded, validate=True)
        if not data: raise ValueError
        return data
    except Exception as exc:
        raise HTTPException(422, "Invalid webcam frame") from exc


@router.post("/start", response_model=BodyLanguageSessionOut, status_code=201)
def start_body_language(payload: BodyLanguageStart, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    interview = db.query(InterviewSession).filter(InterviewSession.id == payload.interview_session_id, InterviewSession.user_id == user.id).first()
    if not interview: raise HTTPException(404, "Interview not found")
    if interview.status == "completed": raise HTTPException(409, "This interview is already completed")
    item = BodyLanguageSession(interview_session_id=interview.id)
    db.add(item)
    try: db.commit(); db.refresh(item)
    except Exception as exc: db.rollback(); raise HTTPException(500, "Could not start body-language session") from exc
    return item


@router.post("/frame", response_model=BodyLanguageFrameOut)
def process_frame(payload: BodyLanguageFrameIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    session = owned_session(db, payload.session_id, user)
    if session.completed_at: raise HTTPException(409, "Body-language session is complete")
    try: metrics = analyze_frame(decode_image(payload.image))
    except BodyLanguageError as exc: raise HTTPException(503, str(exc)) from exc
    timestamp = payload.timestamp or datetime.now(timezone.utc)
    frame = BodyLanguageFrame(session_id=session.id, timestamp=timestamp, eye_contact=metrics["eye_contact"], posture=metrics["posture"], head_pose=metrics["head_pose"], smile=metrics["smile"], blink_rate=metrics["blink_rate"], attention=metrics["attention"], confidence=metrics["confidence"], face_visible=metrics["face_visible"], hands_visible=metrics["hands_visible"])
    db.add(frame)
    try: db.commit(); db.refresh(frame)
    except Exception as exc: db.rollback(); raise HTTPException(500, "Could not save body-language frame") from exc
    return {**metrics, "id": frame.id, "session_id": frame.session_id, "timestamp": frame.timestamp}


@router.post("/stop", response_model=BodyLanguageSummaryOut)
def stop_body_language(payload: BodyLanguageStop, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    session = owned_session(db, payload.session_id, user)
    frames = db.query(BodyLanguageFrame).filter(BodyLanguageFrame.session_id == session.id).all()
    if not frames: raise HTTPException(422, "No body-language frames were recorded")
    averages = {key: sum(getattr(frame, key) for frame in frames) / len(frames) for key in ["eye_contact", "posture", "attention", "confidence", "smile", "blink_rate"]}
    session.completed_at = datetime.now(timezone.utc); session.average_score = round((averages["eye_contact"] + averages["posture"] + averages["attention"] + averages["confidence"]) / 4, 1)
    summary = session.summary or BodyLanguageSummary(session_id=session.id)
    summary.average_eye_contact=round(averages["eye_contact"],1); summary.average_posture=round(averages["posture"],1); summary.average_attention=round(averages["attention"],1); summary.average_confidence=round(averages["confidence"],1); summary.average_smile=round(averages["smile"],1); summary.average_blink_rate=round(averages["blink_rate"],1); summary.overall_score=session.average_score
    db.add(summary); db.commit(); db.refresh(summary); return summary


@router.get("/session/{session_id}", response_model=BodyLanguageSessionOut)
def get_body_language_session(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)): return owned_session(db, session_id, user)


@router.get("/summary/by-interview/{interview_session_id}", response_model=BodyLanguageSummaryOut)
def get_interview_body_language_summary(interview_session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = db.query(BodyLanguageSummary).join(BodyLanguageSession).join(InterviewSession, BodyLanguageSession.interview_session_id == InterviewSession.id).filter(BodyLanguageSession.interview_session_id == interview_session_id, InterviewSession.user_id == user.id).order_by(BodyLanguageSummary.id.desc()).first()
    if not item: raise HTTPException(404, "Body-language summary is not available")
    return item


@router.get("/summary/{session_id}", response_model=BodyLanguageSummaryOut)
def get_body_language_summary(session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    session = owned_session(db, session_id, user)
    if not session.summary: raise HTTPException(404, "Body-language summary is not available")
    return session.summary
