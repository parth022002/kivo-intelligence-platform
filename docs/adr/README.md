# KIVO — Architectural Decision Records (Accepted 2026-12-20)

This directory records architectural and product-engineering decisions made during Phase 0 / Phase 1 of KIVO Intelligence Platform.

## Index
- [0001-modular-monolith.md](./0001-modular-monolith.md) — Modular FastAPI monolith + Celery worker
- [0002-postgres-source-of-truth.md](./0002-postgres-source-of-truth.md) — PostgreSQL 16 + pgvector + FTS + RLS as system of record
- [0003-provider-neutral-ai.md](./0003-provider-neutral-ai.md) — Provider-neutral AI gateway (LangChain + LangGraph), OpenAI default
- [0004-brand-and-theme-system.md](./0004-brand-and-theme-system.md) — Brand Guidelines v1.0 (Evergreen/Teal/Navy) + Dark default w/ Light toggle
- [0005-queue-and-worker-security.md](./0005-queue-and-worker-security.md) — Celery + Redis with HMAC-signed idempotent job dispatch
- [0006-upload-limits-and-ocr.md](./0006-upload-limits-and-ocr.md) — ADR-007/009 Upload limits (25 MB / 150 pages / 100 slides) & text-only R1
- [0007-rls-and-database-roles.md](./0007-rls-and-database-roles.md) — Non-owner `kivo_app` role, `FORCE ROW LEVEL SECURITY`, `SET LOCAL` context
- [0008-retention-and-deletion.md](./0008-retention-and-deletion.md) — Lineage-based deletion, tombstones, 180-day redacted logs
