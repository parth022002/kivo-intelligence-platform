# ADR-0005: Async Queue & Worker Security (ADR-004, ADR-S06)

- **Date:** 2026-12-20
- **Status:** Accepted

## Decision
Use **Celery + Redis** (aligns with Updated Tech Stack dated 20 Dec 2026 and existing `apps/worker` scaffold).
- Job records are persisted in PostgreSQL (`ingestion_jobs` / `export_jobs`) **before** broker dispatch.
- Every task payload carries an HMAC-SHA256 signature (`JOB_SIGNING_SECRET`), `job_id`, `workspace_id`, and `idempotency_key`.
- Workers verify the signature, **reload authoritative job and source permissions from PostgreSQL**, and never trust queue payload fields alone for authorization.
- Jobs are idempotent, bounded by retries with exponential backoff, and record real stage transitions (`QUEUED`, `PROCESSING`, `VERIFYING`, `READY`, `PARTIAL`, `FAILED`, `CANCELLED`).
