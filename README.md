# AI StudyMate

An AI-powered learning workspace for document-grounded study, active recall, spaced repetition and learning analytics.

## Architecture

- **Web:** Next.js App Router, React, TypeScript
- **API:** FastAPI, Pydantic v2, SQLAlchemy 2, Alembic
- **Authentication:** Argon2 password hashing, signed JWT session in an HttpOnly cookie
- **Data:** PostgreSQL; Redis reserved for cache and background work
- **AI:** OpenAI-compatible chat-completions adapter; provider keys remain server-side
- **Operations:** Docker Compose, health checks, GitHub Actions CI

## Repository layout

```
apps/web/                 Next.js application and auth screens
services/api/             FastAPI application
services/api/migrations/  Alembic database migrations
infra/                    Local infrastructure
docs/                     Architecture and operational docs
.github/workflows/        CI
```

## Local development

Requirements: Docker Desktop with Compose.

1. Copy `.env.example` to `.env`.
2. Set a unique `APP_SECRET_KEY` and a strong local PostgreSQL password. Keep the password in `DATABASE_URL` synchronized with `POSTGRES_PASSWORD`.
3. Run `docker compose up --build`.
4. In another terminal, run database migrations: `docker compose exec api alembic upgrade head`.
5. API health: http://localhost:8000/health
6. API docs: http://localhost:8000/docs
7. Web app: http://localhost:3000
8. Register at http://localhost:3000/auth/register or sign in at http://localhost:3000/auth/login.

For local non-Docker API development, install `services/api/requirements.txt`, set `DATABASE_URL` and `APP_SECRET_KEY`, then run `alembic upgrade head` and `uvicorn app.main:app --reload` from `services/api`.

## Authentication API

- `POST /auth/register` — create an account and establish a session.
- `POST /auth/login` — verify credentials and establish a session.
- `POST /auth/logout` — clear the session cookie.
- `GET /auth/me` — return the signed-in account.
- `GET /users/me/profile` and `PUT /users/me/profile` — read/update the current student's profile.

The session is stored in an HttpOnly cookie and is not exposed to browser JavaScript. Browser requests must use `credentials: "include"`. In production, set `AUTH_COOKIE_SECURE=true`, use HTTPS, set a high-entropy `APP_SECRET_KEY`, and configure exact trusted `CORS_ORIGINS`. SameSite=Lax is the default; review the deployment topology and CSRF protections before allowing cross-site cookie use.

## Learning workspace APIs

- `POST /documents` — upload PDF, DOCX, TXT or Markdown; extracted text is stored against the signed-in account.
- `GET /documents` / `GET /documents/{id}` / `DELETE /documents/{id}` — manage your private study library.
- `POST /tutor/ask` — answer questions using only your selected notes and return cited document names.
- `POST /flashcards/generate` — create active-recall cards from one of your documents.
- `GET /flashcards` / `POST /flashcards/{id}/review` — review cards and update a simple spaced-repetition interval.
- `POST /study-plan/generate` / `GET /study-plan` / `POST /study-plan/{id}/complete` — create and track a personal study plan.
- `POST /quizzes/generate` / `GET /quizzes` / `GET /quizzes/{id}` / `POST /quizzes/{id}/attempts` — generate, take and score private practice quizzes.
- `GET /analytics/summary` — account-scoped study metrics, quiz accuracy and recent attempts.

Configure `AI_PROVIDER`, `AI_API_KEY`, `AI_BASE_URL` and `AI_MODEL` on the API service to enable AI features. The adapter calls an OpenAI-compatible `/chat/completions` endpoint. Without a key, AI endpoints return HTTP 503 rather than pretending to generate AI content. The planner has a deterministic notes/profile-based fallback. Uploads accept PDF, DOCX, TXT and Markdown up to `MAX_UPLOAD_MB`; scanned PDFs are OCR-processed asynchronously by the Redis-backed worker (English OCR by default, maximum 100 pages). Extracted document text remains stored until the user deletes the document.

## Asynchronous OCR

The `ocr-worker` Compose service consumes document IDs from Redis, renders scanned PDF pages with PyMuPDF, and runs Tesseract OCR. The API returns a document with `processing_status` set to `queued`; poll `GET /documents` or `GET /documents/{id}` until it becomes `ready` or `failed`. OCR text then becomes available to the tutor, flashcard and quiz features. The original PDF bytes are discarded after successful or failed processing. Install additional Tesseract language packs and set the OCR language explicitly before supporting non-English documents.

Apply database changes with `docker compose exec api alembic upgrade head`; this applies the OCR and later migrations in order.

## Quiz and analytics

Practice quizzes are generated from a selected private document. Correct answers are kept server-side and only returned after submission; attempts are persisted for the signed-in account. The analytics summary aggregates document, flashcard, review, study-task and quiz-attempt metrics. Run the new migration with `docker compose exec api alembic upgrade head`.

## Daily goals and study activity

- `GET /analytics/activity` — account-scoped daily action counts, a seven-day activity strip, current and best streaks, and daily-goal progress. Dates use the timezone saved in the student profile (UTC fallback).
- A study action is a flashcard review, completed planner task, or submitted quiz. The default goal is three actions per local day. Flashcard review timestamps are tracked from this release onward; existing reviews from before migration `0005_flashcard_review_time` are not retroactively dated. Apply the migration with `docker compose exec api alembic upgrade head`.

## Custom daily goals and reminders

- `GET /users/me/study-preferences` and `PUT /users/me/study-preferences` — configure a daily goal of 1–20 study actions and an optional local-time in-app reminder.
- `GET /analytics/activity` includes the configured goal and reminder state. When the reminder time has passed and the goal is incomplete, the dashboard shows a check-in prompt while the student is using the app. This is an in-app reminder, not an email, push notification, or background alert.
- Apply migration `0006_study_preferences` with `docker compose exec api alembic upgrade head`.

## Adaptive study recommendations

- `GET /adaptive/recommendations` — account-scoped, explainable next-step recommendations derived from quiz accuracy, flashcard due dates/review history, ready documents and unfinished plan tasks.
- Recommendations are deterministic and require no AI provider key or schema migration. They refresh with current learning activity and include a reason, estimated duration and destination action.

## Engineering principles

- Tenant-aware data access and least privilege.
- Validate uploads, enforce size/type limits, and avoid logging document contents.
- Treat retrieved document text as untrusted input.
- Use migrations for schema changes; do not call create_all in production.
- Add tests for authorization boundaries and data isolation before production.
- Configure backups, retention, monitoring, rate limits and CSRF protections before public launch.

## Production deployment

A production-oriented Compose overlay is included. Set a real domain, DNS A/AAAA records, a strong unique secret, strong database credentials, and provider credentials in the server environment. Then run:

```bash
docker compose -f docker-compose.yml -f docker-compose.production.yml up --build -d
docker compose -f docker-compose.yml -f docker-compose.production.yml exec api alembic upgrade head
```

Caddy obtains and renews HTTPS certificates automatically. It proxies the web app and same-origin `/api` requests, so browser cookies remain first-party. Production mode rejects weak secrets, insecure cookies and non-HTTPS CORS origins, disables interactive API documentation, adds browser security headers, and rejects cross-origin state-changing requests. Use a current Docker Compose v2 release that supports the `!reset` merge tag. Back up PostgreSQL and Redis volumes and test restoration before accepting real student data. Configure provider credentials only in the server environment; never commit `.env`.

## Status

- Phase 1: repository foundation and service skeleton.
- Phase 2: account registration/login, secure cookie sessions, student profiles, migrations and auth tests.
- Phase 3: private document library, text extraction, grounded AI tutor, AI flashcards, review scheduling, and personal study plans.
- Phase 4: practice quizzes, scored attempts and learning analytics.
- Phase 5: scanned-PDF OCR with a Redis-backed background worker and processing-status polling.
- Phase 6: adaptive study recommendations using quiz, flashcard and planner signals.
- Phase 7: timezone-aware daily goals, activity tracking and study streaks.
- Phase 8: configurable daily action goals and optional local-time in-app reminders.
- Remaining: browser push/email notifications, production deployment and full security hardening.
