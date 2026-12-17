# AI Interview Assistant

An authenticated, AI-assisted interview preparation workspace. The project combines resume analysis, personalized interviews, voice interaction, webcam body-language signals, and performance reporting in one responsive Next.js and FastAPI application.

Text AI uses Gemini (`GEMINI_API_KEY`). Voice transcription and text-to-speech use the existing OpenAI audio integration (`OPENAI_API_KEY`).

## Features

- JWT authentication with rotating refresh tokens.
- PDF/DOCX resume upload, text extraction, skill normalization, and Gemini analysis.
- Resume-backed interview question generation and answer feedback.
- Voice interview recording, transcription, editable transcripts, and spoken questions.
- Optional webcam face, pose, hand, attention, and confidence metrics.
- Analytics reports combining resume, interview, voice, and body-language scores.
- PDF, CSV, and JSON report exports.
- Career recommendations and learning roadmaps.
- Profile settings, password changes, account deletion, theme persistence, loading states, error pages, and keyboard-visible focus styles.
- Request IDs, structured timing/error logs, security headers, database readiness checks, and a local credential-endpoint rate limiter.

## Architecture

```text
Browser (Next.js 15 / React / Tailwind / Recharts)
              │ authenticated JSON and multipart requests
FastAPI API (validation, auth, ownership, logging, exports)
              │
SQLAlchemy ORM ─ PostgreSQL
              │
Gemini text AI · OpenAI audio · OpenCV/MediaPipe · ReportLab
```

The browser owns microphone and camera permissions. Sensitive files are stored under the configured backend upload directories. Every feature query is scoped to the authenticated user.

## Folder structure

```text
backend/
  app/api/              Route handlers for auth, resumes, interviews, voice, body language, reports, and users
  app/core/             Settings and structured logging
  app/database/         SQLAlchemy engine and session dependency
  app/dependencies/     Authentication dependencies
  app/middleware/       Request IDs, timing logs, and security headers
  app/models/           SQLAlchemy models
  app/schemas/          Pydantic request and response schemas
  app/services/         AI, parsing, computer vision, analytics, and exports
  migrations/versions/  Alembic schema revisions
  tests/                Isolated SQLite API/security tests
frontend/
  app/                  Next.js routes and error/404 boundaries
  components/           Shared shell, auth, voice, webcam, and UI components
  lib/api.ts            Typed API client
  hooks/                Client hooks
docs/                   Additional installation notes
```

## Database schema

Alembic manages the schema. The main domains are:

- Users and refresh tokens.
- Resumes, analyses, and normalized skills.
- Interview sessions, questions, answers, and feedback.
- Voice sessions, recordings, and transcripts.
- Body-language sessions, frames, and summaries.
- Performance reports, metrics, career recommendations, and learning plans.

## Installation

Requirements: Python 3.12, Node.js 20+, PostgreSQL, and a Gemini API key. OpenAI is required only for voice STT/TTS.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Create the PostgreSQL database, set the connection string in `.env`, then run:

```powershell
alembic upgrade head
```

## Environment variables

Copy `backend/.env.example` to `backend/.env` and set secrets locally. Never commit `.env`.

```env
ENVIRONMENT=development
LOG_LEVEL=INFO
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/ai_interview_assistant
JWT_SECRET_KEY=use-a-long-random-secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=14
BACKEND_CORS_ORIGINS=http://localhost:3000
GEMINI_API_KEY=your-gemini-key
GEMINI_MODEL=gemini-2.5-flash
OPENAI_API_KEY=your-openai-key
OPENAI_TTS_MODEL=gpt-4o-mini-tts
OPENAI_STT_MODEL=gpt-4o-mini-transcribe
RESUME_UPLOAD_DIR=uploads/resumes
VOICE_UPLOAD_DIR=uploads/voice
```

Frontend uses `NEXT_PUBLIC_API_URL`, defaulting to `http://localhost:8000/api`.

## Run locally

Backend:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Production frontend verification:

```powershell
npm run build
npm run start
```

Health endpoints are `/health` and database-aware `/ready`.

Credential endpoints are protected by a small-process limit of 30 requests per minute per client address. Use a shared rate-limit store when running multiple API workers.

## API documentation

FastAPI provides `/docs` and `/openapi.json`.

Authentication: `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/refresh`, and `POST /api/auth/logout`.

User settings: `GET/PATCH /api/users/me`, `POST /api/users/me/password`, and `DELETE /api/users/me`.

Resume Analyzer: `/api/resumes/upload`, `/api/resumes`, `/api/resumes/{id}`, `/api/resumes/{id}/analyze`, and `/api/resumes/{id}/analysis`.

Interview Engine: `/api/interviews/create`, `/api/interviews`, `/api/interviews/{id}/start`, `/api/interviews/{id}/answer`, `/api/interviews/{id}/finish`, and `/api/interviews/{id}/results`.

Voice: `/api/voice/start`, `/api/voice/record`, `/api/voice/transcribe`, `/api/voice/replay`, `/api/voice/submit`, and `/api/voice/session/{id}`.

Body language: `/api/body-language/start`, `/api/body-language/frame`, `/api/body-language/stop`, and session/summary endpoints.

Analytics: `/api/reports`, `/api/reports/generate`, `/api/reports/{id}`, `/api/analytics`, `/api/analytics/history`, `/api/career`, `/api/learning`, and `/api/export/{pdf,csv,json}/{id}`.

## Testing

Backend tests use isolated in-memory SQLite and do not require PostgreSQL or external AI keys:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

Frontend type-check and production build:

```powershell
cd frontend
npm run build
```

## Screenshots

Suggested portfolio screenshots:

1. Resume dashboard and analysis score.
2. Interview screen with voice and webcam panels.
3. Analytics report with score chart and learning roadmap.

## Future improvements

- Browser-level Playwright journey tests with controlled camera/microphone fixtures.
- Redis-backed distributed rate limiting and job queues for long AI/export tasks.
- Formal structured JSON logging sink and observability dashboards.
- Additional localization and WCAG audit with assistive technology.
