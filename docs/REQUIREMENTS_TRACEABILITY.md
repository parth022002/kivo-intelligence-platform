# KIVO — Requirements Traceability Matrix

Status vocabulary: `LIVE_VERIFIED` | `TESTED` | `IMPLEMENTED` | `NOT_NEEDED_POC` | `OPTIONAL` | `DEFERRED_R2+`

Last updated: 2026-12-20

## 1. Platform, Identity & Workspaces (`KIV-PLT-*`)
| ID | Requirement | Path | Proof | Status |
|---|---|---|---|---|
| KIV-PLT-001 | POC owner mode (Clerk removed per owner decision; optional OIDC retained) | `core/security.py`, `docs/adr/0009-poc-no-clerk-auth.md` | Live Neon CRUD + `pytest` | LIVE_VERIFIED |
| KIV-PLT-002 | Workspaces CRUD persisted in Neon Postgres | `api/v1/workspaces.py`, `/workspaces` | `POST 201` → `GET` → `DELETE 202` | LIVE_VERIFIED |
| KIV-PLT-003 | Backend RBAC + PostgreSQL `FORCE RLS` (recursion fixed in `0004`) | `core/authz.py`, `alembic/0002` + `0004` | Neon `NOBYPASSRLS` `1/0/0` proof | LIVE_VERIFIED |
| KIV-PLT-004 | Brand v1.0 responsive shell (Dark/Light toggle, no Clerk middleware) | `components/shell/app-shell.tsx` | `eslint`, `tsc`, `next build` 16/16 | TESTED |
| KIV-PLT-005 | User preferences & theme persistence | `api/v1/users.py`, `/settings` | `tsc`, `next build` | IMPLEMENTED |
| KIV-PLT-006 | Live API / Neon / Redis / Realtime readiness indicators | `/app`, `api/v1/health.py`, `neon-live-status.tsx` | `/health/ready` `db=up, redis=up`, Realtime WS `live` | LIVE_VERIFIED |
| KIV-PLT-007 | Append-only redacted audit events | `modules/audit/service.py`, `core/logging.py` | `test_log_redaction_and_hmac_job_signing` | TESTED |

## 2. Knowledge Vault, Evidence & Exports (`KIV-SRC-*`, `KIV-EVD-*`, `KIV-ART-*`)
| ID | Requirement | Path | Proof | Status |
|---|---|---|---|---|
| KIV-SRC-001..005 | PDF/DOCX/PPTX limits, validators, coordinate-preserving parsers, `LOW_TEXT_LAYER_NEEDS_OCR` | `modules/sources/validators.py`, `parsers.py`, `api/v1/sources.py` | `test_upload_security.py` + live Neon PDF ingest | LIVE_VERIFIED |
| KIV-SRC-006..008 | Vault search, segment preview, deletion + 30-day tombstones | `api/v1/sources.py`, `/vault` | `test_end_to_end_upload_tutor_export_flow` | TESTED |
| KIV-EVD-001..003 | Claims, server-issued `[S1]` Citation Resolver, Evidence Inspector | `modules/evidence/resolver.py`, `api/v1/evidence.py` | Live Groq `[S1] p. 1` + fabricated `[S99]` stripped | LIVE_VERIFIED |
| KIV-ART-002 | PDF/DOCX study-pack export with references & AI label | `modules/exports/renderer.py`, `api/v1/exports.py` | `test_end_to_end_upload_tutor_export_flow` | TESTED |

## 3. AI Gateway, Redis & Learn Studio (`KIV-LRN-*`)
| ID | Requirement | Path | Proof | Status |
|---|---|---|---|---|
| AI-001 | Provider-neutral LangChain gateway: Groq primary + OpenRouter fallback | `modules/ai/gateway.py` | Groq 609ms + OpenRouter failover live | LIVE_VERIFIED |
| REDIS-001 | Upstash Redis REST client + TLS `rediss://` connectivity | `apps/web/src/lib/redis.ts`, `api/v1/health.py` | REST `PONG`, TLS `PING`, `/health/ready` `up` | LIVE_VERIFIED |
| KIV-LRN-001..004 | Subjects, editable Topic Map, skippable Diagnostic, Priority Planner | `api/v1/learn.py`, `modules/learn/heuristics.py` | Live Neon subject + `pytest` | LIVE_VERIFIED |
| KIV-LRN-005..006 | LangGraph hint-first Tutor (4 modes), prompt-injection boundary, abstention | `modules/learn/tutor_graph.py` | Live Groq `GUIDED_QUESTION` `[S1] p. 1` | LIVE_VERIFIED |
| KIV-LRN-007..012 | Validated Questions, Attempts, Misconceptions, UTC Spaced Review, honest Mastery gate | `api/v1/learn.py`, `modules/learn/heuristics.py` | `pytest` 14/14 passing | TESTED |

## 4. Staged Studios (`DEFERRED_R2+`)
- **Kivo Research** (`/research`), **Kivo Insight** (`/insight`), **Kivo Case** (`/case`) — honest `Planned` preview routes.
