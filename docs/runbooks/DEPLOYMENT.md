# KIVO — Deployment Runbook (Staging & Production)

> **Release Gate:** Do NOT deploy to production until Gate G4 items in `docs/OWNER_INPUTS_AND_API_CHECKLIST.md` are approved, real credentials are stored in cloud secret managers, and live PostgreSQL RLS tests pass against the target `kivo_app` role.

## Recommended Topology
- **Web (`apps/web`):** Vercel (Root directory: `apps/web`, Framework: Next.js, Node 22).
- **API (`apps/api`):** Container host (Railway / Render / Fly.io) using `apps/api/Dockerfile`.
- **Worker (`apps/worker`):** Container host using `apps/worker/Dockerfile` connected to TLS Redis.
- **Database:** Neon PostgreSQL 16 with `pgvector` extension enabled + separate `kivo_app` role (`NOBYPASSRLS`).
- **Storage:** Private Cloudflare R2 bucket (no public read access, strict CORS for signed PUTs only).

## Pre-Deployment Checklist
1. Separate staging and production Clerk instances, DBs, R2 buckets, Redis DBs, and OpenAI spend-capped API keys.
2. Run Alembic migrations against `DATABASE_MIGRATION_URL` (owner role):
   ```bash
   alembic upgrade head
   ```
3. Verify `kivo_app` role cannot bypass RLS:
   ```sql
   SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = 'kivo_app';
   -- Must return: f | f
   ```
4. Configure health probes on API container: `/api/v1/health` (liveness) and `/api/v1/health/ready` (readiness).
5. Verify HTTPS/HSTS, `CORS_ORIGINS` exact allowlist (no wildcard), and `LANGSMITH_TRACING=false` until redaction verified.

## Rollback Procedure
- **Web:** Promote previous Vercel deployment.
- **API / Worker:** Redeploy previous container image tag.
- **Database:** Use expand-contract migrations; run `alembic downgrade -1` only after verifying backups.
