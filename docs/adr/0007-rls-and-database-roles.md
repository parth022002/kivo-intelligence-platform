# ADR-0007: Database Roles & Row-Level Security (ADR-S02)

- **Date:** 2026-12-20
- **Status:** Accepted

## Decision
- Separate database roles: `kivo` (owner/migration role used only by Alembic) and `kivo_app` (application runtime role with `NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS`).
- Every workspace-owned table includes `workspace_id UUID NOT NULL`, has `ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY`, and defines `SELECT`, `INSERT`, `UPDATE`, and `DELETE` policies.
- Request transactions call `SELECT set_config('app.user_id', :uid, true)` and `SELECT set_config('app.service_role', :role, true)` (`SET LOCAL` semantics — automatically cleared on commit/rollback so pooled connections cannot leak tenant context).
- Missing or malformed `app.user_id` **denies all rows** (returns zero rows / rejects writes).
