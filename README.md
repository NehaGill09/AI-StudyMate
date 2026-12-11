# AI StudyMate

An AI-powered learning workspace for document-grounded study, active recall, spaced repetition and learning analytics.

## Architecture

- **Web:** Next.js App Router, React, TypeScript
- **API:** FastAPI, Pydantic v2, SQLAlchemy 2, Alembic
- **Authentication:** Argon2 password hashing, signed JWT session in an HttpOnly cookie
- **Data:** PostgreSQL; Redis reserved for cache and background work
- **AI:** provider-agnostic service boundary; keys remain server-side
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

## Engineering principles

- Tenant-aware data access and least privilege.
- Validate uploads, enforce size/type limits, and avoid logging document contents.
- Treat retrieved document text as untrusted input.
- Use migrations for schema changes; do not call create_all in production.
- Add tests for authorization boundaries and data isolation before production.
- Configure backups, retention, monitoring, rate limits and CSRF protections before public launch.

## Status

- Phase 1: repository foundation and service skeleton.
- Phase 2: account registration/login, secure cookie sessions, student profiles, migrations and auth tests.
- Not yet implemented: document ingestion, AI tutor workflows, flashcard generation, study planning and production deployment.
