# KIVO — Implemented System Architecture (Release 1)

This documents the **actually implemented** Release 1 architecture in `KIVO Code/`.

## Components
- **Frontend (`apps/web`):** Next.js 15 App Router, React 19, TypeScript, Tailwind CSS v4, Kivo Brand v1.0 tokens (`#14263B` Navy default + `#F6F9F7` Light toggle, Evergreen `#153D33`, Teal `#1B9B7A`, Mint `#73D7B5`, Citrus Lime `#C7EA63`, `Inter`), TanStack Query, selective Three.js hero canvas (reduced-motion & WebGL fallback), Lucide Icons.
- **Backend API (`apps/api`):** FastAPI modular monolith under `/api/v1`, Pydantic v2, SQLAlchemy 2.x async, Alembic migrations, redacted structlog JSON logging, correlation ID middleware, security headers, standard error envelopes.
- **Worker (`apps/worker`):** Celery + Redis worker verifying HMAC-SHA256 signed envelopes and reloading authoritative job & source permissions from PostgreSQL before parsing.
- **Data Plane (`infra/`):** PostgreSQL 16 + `pgvector` + GIN FTS + `FORCE ROW LEVEL SECURITY` (non-owner `kivo_app` role without `BYPASSRLS`), Redis 7, MinIO private S3-compatible storage.
- **AI & Orchestration:** Provider-neutral free-tier LangChain gateway (**Groq** `openai/gpt-oss-120b` primary, **OpenRouter** `openai/gpt-4o-mini` fallback; paid-only keys removed), lexical PostgreSQL FTS retrieval, LangGraph stateful tutor workflow (`assemble_context` → `generate_reply` → `verify_citations`), privacy-redacted LangSmith observability (`observability.py`, fail-closed OFF unless key valid), server-issued Citation Resolver (`[S1]` tags only), prompt-injection `<untrusted_source_evidence>` boundary, deterministic learning heuristics & UTC spaced-review scheduler.

## Studio Release Status
- **Active (Release 1):** Home, Workspaces, Knowledge Vault, Evidence Intelligence, Kivo Learn Studio, Exports (PDF/DOCX), Settings & Privacy.
- **Staged / Planned (Honest Preview Routes):** Kivo Research (Phase 5/6), Kivo Insight (Phase 5/6), Kivo Case (Phase 7).
