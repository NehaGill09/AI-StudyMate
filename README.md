# AI StudyMate

An AI-powered learning workspace for document-grounded study, active recall, spaced repetition and learning analytics.

## Architecture

- **Web:** Next.js App Router, React, TypeScript
- **API:** FastAPI, Pydantic v2, SQLAlchemy 2
- **Data:** PostgreSQL; Redis for cache and background work
- **AI:** provider-agnostic service boundary; keys remain server-side
- **Operations:** Docker Compose, health checks, CI, structured configuration

## Repository layout

```
apps/web/                 Next.js application
services/api/             FastAPI application
infra/                    Local infrastructure
docs/                     Architecture and operational docs
.github/workflows/        CI
```

## Local development

Requirements: Docker Desktop with Compose.

1. Copy `.env.example` to `.env` and set strong local secrets.
2. Run `docker compose up --build`.
3. API health: http://localhost:8000/health
4. API docs: http://localhost:8000/docs
5. Web app: http://localhost:3000

The first milestone establishes a runnable, testable foundation. AI features remain disabled until a provider and credentials are configured. Never commit secrets or real student documents.

## Engineering principles

- Tenant-aware data access and least privilege.
- Validate uploads, enforce size/type limits, and avoid logging document contents.
- Treat retrieved document text as untrusted input.
- Use migrations for schema changes.
- Add tests for authorization boundaries and data isolation before production.
- Configure backups, retention, monitoring and rate limits before public launch.

## Status

Phase 1: repository foundation and service skeleton.
