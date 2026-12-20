# KIVO — Requirements Traceability Matrix

Status vocabulary: `IMPLEMENTED` | `TESTED` | `VERIFIED` | `AWAITING_CREDS` | `DEFERRED_R2+`

Last updated: 2026-12-20

## 1. Platform, Identity & Workspaces (`KIV-PLT-*`)
| ID | Priority | Requirement | Module / Path | Test | Status |
|---|---|---|---|---|---|
| KIV-PLT-001 | P0 / R1 | Clerk RS256 JWKS auth, internal UUID mapping | `core/security.py`, `/sign-in` | `test_auth_and_isolation.py` | TESTED (live keys `AWAITING_CREDS`) |
| KIV-PLT-002 | P0 / R1 | Private workspaces CRUD | `api/v1/workspaces.py`, `/workspaces` | `test_auth_and_isolation.py` | TESTED |
| KIV-PLT-003 | P0 / R1 | Backend RBAC + PostgreSQL `FORCE RLS` | `core/authz.py`, `alembic/0002_rls_and_fts.py` | IDOR test passed; live PG RLS pending Docker | IMPLEMENTED |
| KIV-PLT-004 | P0 / R1 | Shared Brand v1.0 app shell (Dark/Light) | `components/shell/app-shell.tsx` | `tsc`, `next build` | IMPLEMENTED |
| KIV-PLT-005 | P0 / R1 | User preferences & theme persistence | `api/v1/users.py`, `/settings` | `tsc` | IMPLEMENTED |
| KIV-PLT-006 | P0 / R1 | Visible workspace context, jobs & API health | `/app`, `AppShell` | Live `/health` probe | IMPLEMENTED |
| KIV-PLT-007 | P0 / R1 | Append-only redacted audit events | `modules/audit/service.py`, `core/logging.py` | `test_log_redaction_and_hmac_job_signing` | TESTED |

## 2. Knowledge Vault & Evidence (`KIV-SRC-*`, `KIV-EVD-*`, `KIV-ART-*`)
| ID | Priority | Requirement | Module / Path | Test | Status |
|---|---|---|---|---|---|
| KIV-SRC-001..003 | P0 / R1 | PDF/DOCX/PPTX limits, presigned URLs, magic bytes, macro/zip-bomb defense, immutable checksum | `modules/sources/validators.py`, `api/v1/sources.py`, `core/storage.py` | `test_upload_security.py` | TESTED |
| KIV-SRC-004..005 | P0 / R1 | HMAC-signed Celery worker + coordinate-preserving parsers + `LOW_TEXT_LAYER_NEEDS_OCR` | `modules/sources/parsers.py`, `apps/worker/.../tasks.py` | `test_upload_security.py`, `test_log_redaction_and_hmac_job_signing` | TESTED |
| KIV-SRC-006..008 | P0 / R1 | Vault search, segment preview, lineage deletion & tombstones | `api/v1/sources.py`, `/vault` | `test_end_to_end_upload_tutor_export_flow` | TESTED |
| KIV-EVD-001..003 | P0 / R1 | Claims, Evidence Inspector, server-issued `[S1]` Citation Resolver | `modules/evidence/resolver.py`, `api/v1/evidence.py`, `/learn` | `test_citation_resolver_strips_fabricated_tags_and_wraps_injection` | TESTED |
| KIV-ART-002 | P1 / R1 | PDF/DOCX export with provenance & AI-assistance label | `modules/exports/renderer.py`, `api/v1/exports.py` | `test_end_to_end_upload_tutor_export_flow` | TESTED |

## 3. Kivo Learn Studio (`KIV-LRN-*`)
| ID | Priority | Requirement | Module / Path | Test | Status |
|---|---|---|---|---|---|
| KIV-LRN-001..004 | P1 / R1 | Subjects (Course Mode), editable Topic Map, skippable Diagnostic, Priority Planner | `api/v1/learn.py`, `modules/learn/heuristics.py` | `test_mastery_gating_and_priority_renormalization` | TESTED |
| KIV-LRN-005..006 | P1 / R1 | LangGraph hint-first Tutor (4 modes), prompt-injection boundary, abstention | `modules/learn/tutor_graph.py`, `modules/ai/gateway.py` | `test_end_to_end_upload_tutor_export_flow` | TESTED (live LLM `AWAITING_CREDS`) |
| KIV-LRN-007..012 | P1 / R1 | Validated Questions, immutable Attempts, Misconceptions, UTC Spaced Review, honest Mastery gate | `api/v1/learn.py`, `modules/learn/heuristics.py` | `test_spaced_review_and_misconceptions`, `test_mastery_gating_and_priority_renormalization` | TESTED |
| KIV-LRN-013 | P1.5 | Concept-application task API | `api/v1/learn.py` | Schema verified | IMPLEMENTED |

## 4. Staged Studios (`DEFERRED_R2+`)
- **Kivo Research** (`/research`) — `DEFERRED_R2+` (honest Planned overview page)
- **Kivo Insight** (`/insight`) — `DEFERRED_R2+` (honest Planned overview page)
- **Kivo Case** (`/case`) — `DEFERRED_R2+` (honest Planned overview page)
