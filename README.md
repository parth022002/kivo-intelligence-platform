# KIVO — Intelligence Platform

> **Learn. Discover. Understand.** One platform. Endless possibilities.

Evidence-first AI learning, research, and knowledge platform built as a modular monorepo aligned with **KIVO PDRD v1.0**, **Security, Privacy & Safety Standard v1.0**, and **Brand Guidelines v1.0**.

## Live Connected POC Stack
- **Frontend (`apps/web`):** Next.js 15 App Router, React 19, TypeScript, Tailwind CSS v4, Kivo Brand v1.0 tokens (Dark Navy `#14263B` default + Light `#F6F9F7` toggle), TanStack Query, selective Three.js hero canvas, `@neon/realtime`, `@upstash/redis`.
- **Backend API (`apps/api`):** FastAPI modular monolith (`/api/v1`, **45 OpenAPI paths**), SQLAlchemy 2.x async, Alembic (`0001`–`0004`), `structlog` redacted JSON logging.
- **Database & Realtime:** **Neon Lakebase Postgres 18.7** (`pgvector 0.8.7`, 32 `FORCE ROW LEVEL SECURITY` tables, GIN FTS) + **Neon Realtime** (non-RLS `platform_status_events`).
- **Cache / Queue:** **Upstash Redis** (REST + TLS `rediss://`) & Celery worker (`apps/worker`) with HMAC-SHA256 signed envelopes.
- **AI Gateway:** Provider-neutral LangChain + LangGraph gateway — **Groq** (`openai/gpt-oss-120b` primary) + **OpenRouter** (`openai/gpt-4o-mini` automatic fallback), prompt-injection `<untrusted_source_evidence>` boundary, server-issued `[S1]` Citation Resolver.
- **Auth:** **`AUTH_MODE=poc`** (no Clerk login wall; optional RS256 OIDC/Clerk retained in backend for future multi-user production).

## Run Locally (Zero Docker Required)
1. Ensure `.env.local` has your Neon, Groq, OpenRouter, and Upstash vars (see `.env.example`).
2. Start FastAPI:
   ```powershell
   apps\api\.venv\Scripts\uvicorn.exe kivo_api.main:app --reload --port 8000
   ```
3. Start Next.js (injecting root `.env.local` for Neon Realtime & Upstash):
   ```powershell
   npx neon-env run -- pnpm --filter @kivo/web dev
   ```
   (Or copy `NEON_REALTIME_*`, `DATABASE_URL`, and `UPSTASH_REDIS_REST_*` into `apps/web/.env.local`.)

Web: `http://localhost:3000` · API Docs: `http://localhost:8000/docs` · Readiness: `http://localhost:8000/api/v1/health/ready`

## Key Documentation
- **[Owner Inputs & API Checklist](docs/OWNER_INPUTS_AND_API_CHECKLIST.md)** — verified services & remaining pending items.
- [Development Progress](docs/DEVELOPMENT_PROGRESS.md)
- [Requirements Traceability](docs/REQUIREMENTS_TRACEABILITY.md)
- [Discovery & Conflicts](docs/DISCOVERY_AND_CONFLICTS.md)
- [ADRs (`0001`–`0009`)](docs/adr/README.md)
- [System Architecture](docs/architecture/SYSTEM_ARCHITECTURE.md)
- [Database Schema & RLS](docs/architecture/DATABASE_SCHEMA.md)
- [API Documentation](docs/api/API_DOCUMENTATION.md)
- [Threat Model](docs/security/THREAT_MODEL.md)
- [Deployment Runbook](docs/runbooks/DEPLOYMENT.md)
