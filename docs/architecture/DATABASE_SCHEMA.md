# KIVO — Database Schema & RLS Overview

Authoritative schema lives in `apps/api/src/kivo_api/models/` and Alembic migrations:
- `apps/api/alembic/versions/0001_kivo_r1_schema.py` — Full Release 1 tables, FKs, check constraints, and indexes.
- `apps/api/alembic/versions/0002_rls_and_fts.py` — `kivo_current_user_id()`, `kivo_is_service()`, `idx_source_segments_fts` GIN index, `FORCE ROW LEVEL SECURITY` policies for `SELECT`/`INSERT`/`UPDATE`/`DELETE`, append-only `audit_events`, and least-privilege grants for `kivo_app`.

## Table Groups
1. **Identity & Tenancy:** `users`, `user_preferences`, `workspaces`, `workspace_members`, `consent_records`
2. **Knowledge Vault & Ingestion:** `sources`, `source_versions`, `source_segments` (with `vector(1536)` embedding + metadata), `ingestion_jobs`, `source_permissions`
3. **Evidence Intelligence:** `claims`, `claim_evidence` (`SUPPORTS` / `QUALIFIES` / `CONTRADICTS`)
4. **Kivo Learn Studio:** `subjects`, `learning_outcomes`, `topics`, `topic_edges`, `questions`, `question_options`, `diagnostic_sessions`, `attempts` (immutable), `misconceptions`, `review_items`, `tutor_sessions`, `tutor_turns`, `application_tasks`
5. **Platform & Privacy:** `ai_runs`, `artifacts`, `export_jobs`, `audit_events` (append-only), `usage_events`, `deletion_requests`, `deletion_tombstones`, `idempotency_keys`

## RLS Isolation Guarantee (ADR-0007)
- `kivo_app` has `NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS`.
- Request handlers call `set_config('app.user_id', :uid, true)` (`SET LOCAL` semantics).
- Missing or malformed `app.user_id` returns `NULL` → policies deny all rows automatically.
