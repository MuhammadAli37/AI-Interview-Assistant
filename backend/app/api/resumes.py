from pathlib import Path
from uuid import uuid4
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, selectinload
from app.core.config import settings
from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.resume import Resume, ResumeAnalysis, ResumeSkill
from app.models.user import User
from app.schemas.resume import ResumeAnalysisOut, ResumeListOut, ResumeOut
from app.services.resume_ai import ResumeAIError, analyze_resume
from app.services.resume_parser import ResumeExtractionError, extract_text

router = APIRouter(prefix="/resumes", tags=["Resumes"])
MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED = {"pdf": "application/pdf", "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}

def owned_resume(db: Session, resume_id: int, user: User) -> Resume:
    resume = db.query(Resume).options(selectinload(Resume.skills), selectinload(Resume.analysis)).filter(Resume.id == resume_id, Resume.user_id == user.id).first()
    if not resume: raise HTTPException(404, "Resume not found")
    return resume

@router.post("/upload", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    suffix = Path(file.filename or "").suffix.lower().lstrip(".")
    if suffix not in ALLOWED or (file.content_type and file.content_type not in {ALLOWED[suffix], "application/octet-stream"}): raise HTTPException(400, "Only PDF and DOCX resumes are supported")
    content = await file.read()
    if len(content) > MAX_FILE_SIZE: raise HTTPException(413, "Resume must be 10 MB or smaller")
    if not content: raise HTTPException(400, "The uploaded file is empty")
    if db.query(Resume).filter(Resume.user_id == user.id, Resume.original_filename == file.filename, Resume.file_size == len(content)).first(): raise HTTPException(409, "This resume has already been uploaded")
    upload_dir = Path(settings.resume_upload_dir); upload_dir.mkdir(parents=True, exist_ok=True)
    stored = f"{uuid4().hex}.{suffix}"; path = upload_dir / stored; path.write_bytes(content)
    resume = Resume(user_id=user.id, original_filename=file.filename or stored, stored_filename=stored, file_size=len(content), file_type=suffix, analysis_status="pending")
    db.add(resume)
    try: db.commit(); db.refresh(resume)
    except Exception as exc: db.rollback(); path.unlink(missing_ok=True); raise HTTPException(500, "Could not save resume") from exc
    return resume

@router.post("/{resume_id}/analyze", response_model=ResumeAnalysisOut)
def analyze(resume_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    resume = owned_resume(db, resume_id, user); path = Path(settings.resume_upload_dir) / resume.stored_filename; resume.analysis_status = "analyzing"; db.commit()
    try:
        result = analyze_resume(extract_text(path, resume.file_type)); analysis = resume.analysis or ResumeAnalysis(resume_id=resume.id)
        analysis.summary=result.get("career_summary"); analysis.education=result.get("education"); analysis.experience=result.get("experience"); analysis.projects=result.get("projects"); analysis.skills=result.get("skills"); analysis.strengths=result.get("strengths"); analysis.weaknesses=result.get("weaknesses"); analysis.suggestions=result.get("improvement_suggestions"); analysis.resume_score=max(0,min(100,int(result.get("resume_score",0)))); analysis.raw_ai_response=result
        db.add(analysis); resume.skills.clear()
        for category, names in (result.get("skills") or {}).items():
            for name in names: resume.skills.append(ResumeSkill(name=name, category=category))
        resume.analysis_status="completed"; db.commit(); db.refresh(analysis); return analysis
    except (ResumeExtractionError, ResumeAIError) as exc:
        db.rollback(); resume.analysis_status="failed"; db.commit(); raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        db.rollback(); resume.analysis_status="failed"; db.commit(); raise HTTPException(500, "Could not analyze this resume") from exc

@router.get("", response_model=list[ResumeListOut])
def list_resumes(search: str | None = None, status_filter: str | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query=db.query(Resume).options(selectinload(Resume.skills), selectinload(Resume.analysis)).filter(Resume.user_id==user.id)
    if search:
        term=f"%{search.lower()}%"; query=query.outerjoin(ResumeSkill).filter(or_(Resume.original_filename.ilike(term), ResumeSkill.name.ilike(term)))
    if status_filter: query=query.filter(Resume.analysis_status==status_filter)
    return query.distinct().order_by(Resume.uploaded_at.desc()).all()

@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(resume_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)): return owned_resume(db, resume_id, user)

@router.get("/{resume_id}/analysis", response_model=ResumeAnalysisOut)
def get_analysis(resume_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    resume=owned_resume(db,resume_id,user)
    if not resume.analysis: raise HTTPException(404,"This resume has not been analyzed yet")
    return resume.analysis

@router.delete("/{resume_id}", status_code=204)
def delete_resume(resume_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    resume=owned_resume(db,resume_id,user); (Path(settings.resume_upload_dir)/resume.stored_filename).unlink(missing_ok=True); db.delete(resume); db.commit()
