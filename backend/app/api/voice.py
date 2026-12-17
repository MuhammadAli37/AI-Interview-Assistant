from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.interview import InterviewQuestion, InterviewSession
from app.models.user import User
from app.models.voice import VoiceRecording, VoiceSession, VoiceTranscript
from app.schemas.interview import AnswerCreate, AnswerOut
from app.schemas.voice import VoiceReplayRequest, VoiceSessionOut, VoiceStart, VoiceSubmitRequest, VoiceTranscriptOut, VoiceTranscribeRequest, VoiceRecordingOut
from app.services.interview_ai import InterviewAIError
from app.services.voice_ai import VoiceAIError, synthesize_question, transcribe_audio

router = APIRouter(prefix="/voice", tags=["Voice Interviews"])
MAX_AUDIO_SIZE = 25 * 1024 * 1024
ALLOWED_EXTENSIONS = {"webm", "wav", "mp3", "mp4", "mpeg", "mpga", "m4a", "ogg", "flac"}


def _voice_options():
    return (selectinload(VoiceSession.recordings).selectinload(VoiceRecording.transcript),)


def owned_voice(db: Session, voice_session_id: int, user: User) -> VoiceSession:
    item = db.query(VoiceSession).join(InterviewSession, VoiceSession.interview_session_id == InterviewSession.id).options(*_voice_options()).filter(VoiceSession.id == voice_session_id, InterviewSession.user_id == user.id).first()
    if not item:
        raise HTTPException(404, "Voice session not found")
    return item


def owned_recording(db: Session, recording_id: int, user: User) -> VoiceRecording:
    item = db.query(VoiceRecording).join(VoiceSession).join(InterviewSession, VoiceSession.interview_session_id == InterviewSession.id).options(selectinload(VoiceRecording.transcript)).filter(VoiceRecording.id == recording_id, InterviewSession.user_id == user.id).first()
    if not item:
        raise HTTPException(404, "Voice recording not found")
    return item


@router.post("/start", response_model=VoiceSessionOut, status_code=status.HTTP_201_CREATED)
def start_voice(payload: VoiceStart, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    interview = db.query(InterviewSession).filter(InterviewSession.id == payload.interview_session_id, InterviewSession.user_id == user.id).first()
    if not interview:
        raise HTTPException(404, "Interview not found")
    if interview.status == "completed":
        raise HTTPException(409, "This interview is already completed")
    if interview.status == "created":
        interview.status = "active"
        interview.started_at = datetime.now(timezone.utc)
    item = VoiceSession(interview_session_id=interview.id, voice_name=payload.voice_name, language=payload.language, status="active")
    db.add(item)
    try:
        db.commit()
        db.refresh(item)
    except Exception as exc:
        db.rollback()
        raise HTTPException(500, "Could not start voice interview") from exc
    return owned_voice(db, item.id, user)


@router.post("/record", response_model=VoiceRecordingOut)
async def record_voice(voice_session_id: int = Form(...), duration_seconds: int | None = Form(default=None), file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    voice_session = owned_voice(db, voice_session_id, user)
    if voice_session.status != "active":
        raise HTTPException(409, "Voice session is not active")
    extension = Path(file.filename or "").suffix.lower().lstrip(".")
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Unsupported audio format")
    content = await file.read()
    if not content:
        raise HTTPException(400, "The recording is empty")
    if len(content) > MAX_AUDIO_SIZE:
        raise HTTPException(413, "Audio recording must be 25 MB or smaller")
    directory = Path(settings.voice_upload_dir)
    directory.mkdir(parents=True, exist_ok=True)
    stored = f"{uuid4().hex}.{extension}"
    path = directory / stored
    path.write_bytes(content)
    recording = VoiceRecording(voice_session_id=voice_session.id, audio_path=stored, duration_seconds=duration_seconds)
    db.add(recording)
    try:
        db.commit()
        db.refresh(recording)
    except Exception as exc:
        db.rollback()
        path.unlink(missing_ok=True)
        raise HTTPException(500, "Could not save audio recording") from exc
    return recording


@router.post("/transcribe", response_model=VoiceTranscriptOut)
def transcribe_voice(payload: VoiceTranscribeRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    recording = owned_recording(db, payload.recording_id, user)
    if recording.transcript:
        return recording.transcript
    path = Path(settings.voice_upload_dir) / recording.audio_path
    if not path.is_file():
        raise HTTPException(404, "Audio file not found")
    voice_session = owned_voice(db, recording.voice_session_id, user)
    try:
        transcript_text, confidence = transcribe_audio(path, payload.language or voice_session.language)
    except VoiceAIError as exc:
        raise HTTPException(502, str(exc)) from exc
    transcript = VoiceTranscript(recording_id=recording.id, transcript=transcript_text, confidence=confidence, edited=False)
    db.add(transcript)
    try:
        db.commit()
        db.refresh(transcript)
    except Exception as exc:
        db.rollback()
        raise HTTPException(500, "Could not save transcript") from exc
    return transcript


@router.post("/replay")
def replay_question(payload: VoiceReplayRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    voice_session = owned_voice(db, payload.voice_session_id, user)
    question = db.query(InterviewQuestion).filter(InterviewQuestion.id == payload.question_id, InterviewQuestion.session_id == voice_session.interview_session_id).first()
    if not question:
        raise HTTPException(404, "Question not found in this interview")
    directory = Path(settings.voice_upload_dir)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"tts-{uuid4().hex}.mp3"
    try:
        synthesize_question(question.question, path, payload.voice_name or voice_session.voice_name, payload.speed)
    except VoiceAIError as exc:
        path.unlink(missing_ok=True)
        raise HTTPException(502, str(exc)) from exc
    return FileResponse(path, media_type="audio/mpeg", filename="interviewer-question.mp3")


@router.post("/submit", response_model=AnswerOut)
def submit_voice(payload: VoiceSubmitRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    voice_session = owned_voice(db, payload.voice_session_id, user)
    transcript = db.query(VoiceTranscript).join(VoiceRecording).filter(VoiceTranscript.id == payload.transcript_id, VoiceRecording.voice_session_id == voice_session.id).first()
    if not transcript:
        raise HTTPException(404, "Transcript not found in this voice session")
    text = (payload.edited_transcript if payload.edited_transcript is not None else transcript.transcript).strip()
    if not text:
        raise HTTPException(422, "Transcript cannot be empty")
    if payload.edited_transcript is not None:
        transcript.transcript = text
        transcript.edited = True
    try:
        from app.api.interviews import answer_interview
        answer = answer_interview(voice_session.interview_session_id, AnswerCreate(question_id=payload.question_id, answer=text, duration_seconds=payload.duration_seconds), db, user)
        db.commit()
        return answer
    except HTTPException:
        db.rollback()
        raise
    except InterviewAIError as exc:
        db.rollback()
        raise HTTPException(502, str(exc)) from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(500, "Could not submit voice answer") from exc


@router.get("/session/{voice_session_id}", response_model=VoiceSessionOut)
def get_voice_session(voice_session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)): return owned_voice(db, voice_session_id, user)


@router.delete("/session/{voice_session_id}", status_code=204)
def delete_voice_session(voice_session_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    item = owned_voice(db, voice_session_id, user)
    for recording in item.recordings:
        (Path(settings.voice_upload_dir) / recording.audio_path).unlink(missing_ok=True)
    db.delete(item)
    db.commit()
