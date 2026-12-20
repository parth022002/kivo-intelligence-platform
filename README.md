# KIVO — Intelligence Platform

> **Learn. Discover. Understand.** One platform. Endless possibilities.

Evidence-first AI learning, research, and knowledge platform built as a modular monorepo aligned with **KIVO PDRD v1.0**, **Security, Privacy & Safety Standard v1.0**, **Brand Guidelines v1.0**, and **Updated Technology Stack (20 Dec 2026)**.

## Release 1 Scope
- **Active:** Shared Platform Shell, Clerk RS256 Authentication, Private Workspaces (RBAC + PostgreSQL `FORCE RLS`), **Knowledge Vault** (PDF/DOCX/PPTX validated upload, coordinate-preserving parsing, hybrid search), **Evidence Intelligence** (server-issued Citation Resolver & Inspector), **Kivo Learn Studio** (Subjects, Topic Map, Skippable Diagnostic, Deterministic Priority Planner, LangGraph Hint-First Tutor, Validated Practice, Misconceptions, UTC Spaced Review, Honest Progress), PDF/DOCX Exports, and Privacy Centre.
- **Staged / Planned (Honest Preview Routes):** Kivo Research (Phase 5/6), Kivo Insight (Phase 5/6), Kivo Case (Phase 7).

## Architecture
- `apps/web`: Next.js 15 App Router, React 19, TypeScript, Tailwind CSS v4, Kivo Brand v1.0 tokens (Dark Navy `#14263B` default + Light `#F6F9F7` toggle), TanStack Query, selective Three.js hero canvas.
- `apps/api`: FastAPI modular monolith (`/api/v1`), Pydantic v2, SQLAlchemy 2.x async, Alembic + `FORCE RLS`, LangChain + LangGraph, PyMuPDF / python-docx / python-pptx / reportlab.
- `apps/worker`: Celery + Redis worker with HMAC-SHA256 signed job envelopes.
- `infra`: Docker Compose (`pgvector/pgvector:pg16`, `redis:7-alpine`, `minio/minio`, least-privilege `kivo_app` DB role).
- `docs`: Owner Inputs Checklist, Discovery & Conflicts, Traceability Matrix, ADRs, Architecture, Schema, API, Threat Model, and Runbooks.

## Key Documentation
- **[Owner Inputs & API Checklist](docs/OWNER_INPUTS_AND_API_CHECKLIST.md)** — Start here for required accounts, env vars, and owner decisions.
- [Discovery & Conflicts](docs/DISCOVERY_AND_CONFLICTS.md)
- [Requirements Traceability](docs/REQUIREMENTS_TRACEABILITY.md)
- [System Architecture](docs/architecture/SYSTEM_ARCHITECTURE.md)
- [Database Schema & RLS](docs/architecture/DATABASE_SCHEMA.md)
- [API Documentation](docs/api/API_DOCUMENTATION.md)
- [Threat Model](docs/security/THREAT_MODEL.md)
- [Local Development Runbook](docs/runbooks/LOCAL_DEVELOPMENT.md)
- [Development Progress](docs/DEVELOPMENT_PROGRESS.md)

## Quick Start
1. Copy `.env.example` to `.env` (and `apps/web/.env.local`).
2. Start local infra: `docker compose -f infra/docker-compose.yml up -d`
3. Run migrations (owner role): `cd apps/api; .venv\Scripts\alembic.exe upgrade head`
4. Start API: `apps\api\.venv\Scripts\uvicorn.exe kivo_api.main:app --reload --port 8000`
5. Start Web: `pnpm --filter @kivo/web dev`

Web: `http://localhost:3000` · API Docs: `http://localhost:8000/docs` · Health: `http://localhost:8000/api/v1/health` · MinIO: `http://localhost:9001`
