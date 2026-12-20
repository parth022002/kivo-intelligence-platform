# ADR-0009: POC Mode — No Clerk Auth Required

- **Date:** 2026-12-20
- **Status:** Accepted by owner

## Context
The owner confirmed this project is currently a **POC** and does not want Clerk authentication blocking setup or demos.

## Decision
1. Set `AUTH_MODE=poc` as the default in `apps/api` (`config.py` / `.env.example`). Requests automatically resolve to one persistent database user (`poc-local-owner`) stored in **Neon Postgres**, while still setting transaction-scoped `SET LOCAL app.user_id` and recording workspace audit events.
2. Remove `@clerk/nextjs`, `clerkMiddleware`, and all Clerk banners/login walls from `apps/web`. `/sign-in` redirects directly to `/app`.
3. Keep the fail-closed RS256 JWKS verification path in `apps/api/src/kivo_api/core/security.py` behind `AUTH_MODE=clerk` so enabling real multi-user authentication later requires no schema or API rewrite.

## Trade-off / Guardrail
POC mode is strictly for **local / private demo use**. Before onboarding real external users, switch `AUTH_MODE=clerk` (or another OIDC provider) and use a `NOBYPASSRLS` database role (`kivo_app`).
