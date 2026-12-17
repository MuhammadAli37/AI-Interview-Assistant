import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi import Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.api import auth, users, resumes, interviews, voice, body_language, reports
from app.core.config import settings
from app.database.session import create_tables, get_db
from app.core.logging import configure_logging
from app.middleware.request_logging import AuthRateLimitMiddleware, RequestLoggingMiddleware

configure_logging(settings.log_level)
logger = logging.getLogger(__name__)
@asynccontextmanager
async def lifespan(_app: FastAPI):
    create_tables()
    yield

app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(AuthRateLimitMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=settings.backend_cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(auth.router, prefix="/api")
app.include_router(users.router, prefix="/api")
app.include_router(resumes.router, prefix="/api")
app.include_router(interviews.router, prefix="/api")
app.include_router(voice.router, prefix="/api")
app.include_router(body_language.router, prefix="/api")
app.include_router(reports.router, prefix="/api")

@app.get("/health", tags=["System"])
def health() -> dict[str, str]: return {"status": "ok"}

@app.get("/ready", tags=["System"])
def readiness(db: Session = Depends(get_db)) -> dict[str, str]:
    """Confirm the API process and database are ready to serve requests."""
    db.execute(text("SELECT 1"))
    return {"status": "ready"}

@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled_exception method=%s path=%s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred."})
