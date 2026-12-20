# KIVO — Owner Inputs & API Configuration Checklist

> **Security rule:** NEVER put real API keys, database passwords, private tokens, webhook secrets, or credentials in this file or commit them to Git. Store real secrets only in local ignored `.env` files or your approved cloud secret manager.

Last updated: 2026-12-20 (Phase 0 Discovery)

## Legend — Owner Action Statuses
- `NOT NEEDED` — Not required for the current release scope.
- `NOT STARTED` — Planned; setup has not begun.
- `OWNER ACTION REQUIRED` — Waiting on account creation, key provisioning, purchase, or approval from you.
- `CONFIGURED` — Credentials or setting provided in environment configuration.
- `VERIFIED` — Tested end-to-end against the target environment.
- `BLOCKED` — Cannot proceed until an upstream dependency or decision is resolved.

---

## 1. Required & Optional Accounts

| Service / Category | Recommended Provider | Release Scope | Mandatory? | Status | Free Tier Verified? |
|---|---|---|---|---|---|
| Source Control & CI | GitHub | R1 | Yes (for remote CI/deploy) | OWNER ACTION REQUIRED | Yes (GitHub Free for public/private repos + Actions minutes) |
| Frontend Hosting | Vercel | R1 | Yes (for prod deploy) | NOT STARTED | Yes (Hobby free tier for non-commercial; Pro paid for commercial/team) |
| Backend API & Worker Hosting | Railway / Render / Fly.io (or AWS/GCP) | R1 | Yes (for prod deploy) | OWNER ACTION REQUIRED | Limited/trial depending on provider; budget approval needed |
| PostgreSQL + pgvector | Local Docker (`pgvector/pgvector:pg16`) for dev; **Neon** for cloud | R1 | Yes | NOT STARTED | Yes (Neon Free tier available; check compute/storage caps & region) |
| Authentication & Sessions | **None (POC Mode)** — optional Clerk (`AUTH_MODE=clerk`) for future prod | R1 | **No (POC)** | **NOT NEEDED** | N/A |
| Object Storage (private) | MinIO (local Docker); **Cloudflare R2** or AWS S3 (prod) | R1 | Yes | NOT STARTED | Yes (R2 has free allowance + zero egress fees; S3 has limited free tier) |
| LLM Provider (chat/tutor/structured) | **Groq** (`openai/gpt-oss-120b` primary) + **OpenRouter** (`openai/gpt-4o-mini` fallback) | R1 (AI features) | Yes for live AI | **VERIFIED** (POC keys in `.env.local`) | Yes (Groq active; OpenRouter verified live) |
| Embedding Provider | **Decision needed:** OpenAI `text-embedding-3-small`, Gemini `text-embedding-004`, or local/HF | R1 (semantic RAG) | Yes for vector RAG | OWNER ACTION REQUIRED | Check terms — avoid free tiers that train on private user content |
| Redis / Queue Broker | Local Docker Redis for dev; **Upstash Redis** (or managed Redis) for prod | R1 (async jobs / rate limits) | Yes for Celery/rate-limit | NOT STARTED | Yes (Upstash has a free tier; confirm Celery broker compatibility/cmd limits) |
| AI Observability & Evals | LangSmith | Optional (R1+) | No (only with PII redaction) | NOT NEEDED (until approved) | Yes (Developer free tier; disable raw prompt capture until redaction verified) |
| Error Tracking & Telemetry | Sentry + OpenTelemetry | Optional (R1 prod) | Recommended for prod | NOT STARTED | Yes (Sentry Developer free tier) |
| Malware Scanning | ClamAV container (local/self-hosted) | R1 (pilot gate) | Recommended before real uploads | NOT STARTED | Yes (open source) |

> **Important privacy note (KIVO Security Standard KSS-044 / KSS-046):** Do **not** use a free-tier AI API whose terms allow training on user-submitted prompts/documents for real private user data. Keep synthetic fixtures for dev/testing until DPA / no-training terms are confirmed.

---

## 2. API & Environment Configuration Details

### 2.1 Public vs. Private Variable Classification

| Category | Variable Names | Safe to Expose to Browser? |
|---|---|---|
| **Public (frontend)** | `NEXT_PUBLIC_APP_URL`, `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, `NEXT_PUBLIC_CLERK_SIGN_IN_URL`, `NEXT_PUBLIC_CLERK_SIGN_UP_URL`, `NEXT_PUBLIC_SENTRY_DSN` | YES (non-secret public config) |
| **Non-secret identifiers** | `APP_ENV`, `LOG_LEVEL`, `STORAGE_REGION`, `STORAGE_BUCKET`, `AI_PROVIDER_DEFAULT`, `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSION`, `MAX_UPLOAD_BYTES`, `MAX_DOCUMENT_PAGES`, `OTEL_EXPORTER_OTLP_ENDPOINT` | Server-side config |
| **Private secrets** | `CLERK_SECRET_KEY`, `CLERK_WEBHOOK_SECRET`, `DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `DATABASE_MIGRATION_URL`, `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY`, `JOB_SIGNING_SECRET`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `OPENROUTER_API_KEY`, `LANGSMITH_API_KEY`, `SENTRY_AUTH_TOKEN`, `QSTASH_TOKEN`, `QSTASH_CURRENT_SIGNING_KEY`, `QSTASH_NEXT_SIGNING_KEY` | **NO — server/secret manager only** |

### 2.2 Integration Reference

| Provider | Purpose | Official Site | Account / Dashboard | Required Env Vars | Mandatory? | Recommended Setup | Dev vs Prod | Verification Step |
|---|---|---|---|---|---|---|---|---|
| **GitHub** | Repo hosting, PR review, GitHub Actions CI | https://github.com | https://github.com/new | Repo secrets only | Yes (CI/CD) | Dedicated private repo for `KIVO Code` (separate from parent dir `.git`) | Same repo; env-scoped secrets | Push branch → Actions CI green |
| **Clerk** | Auth, login, signup, sessions, OIDC/JWT | https://clerk.com | https://dashboard.clerk.com | `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY`, `CLERK_JWKS_URL`, `CLERK_ISSUER`, `CLERK_JWT_AUDIENCE`, `CLERK_WEBHOOK_SECRET` (optional) | Yes | Separate Dev & Prod Clerk instances; disable public metadata privilege claims | Dev keys locally; Prod keys in Vercel/host | Sign in on `/learn` → call `GET /api/v1/workspaces` → 200 OK (401 without token) |
| **PostgreSQL + pgvector** (Neon) | System of record, RLS, FTS, vector retrieval | https://neon.tech | https://console.neon.tech | `DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `DATABASE_MIGRATION_URL` | Yes | Local Docker (`pgvector:pg16`); Neon in staging/prod with separate `kivo_app` non-owner role (no `BYPASSRLS`) | Docker local; Neon branches for staging/prod | `alembic upgrade head` + RLS isolation test suite pass |
| **Object Storage** (MinIO / Cloudflare R2) | Private immutable uploads, exports | https://developers.cloudflare.com/r2/ | https://dash.cloudflare.com | `STORAGE_PROVIDER`, `STORAGE_ENDPOINT_URL`, `STORAGE_REGION`, `STORAGE_BUCKET`, `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY`, `STORAGE_FORCE_PATH_STYLE`, `SIGNED_URL_TTL_SECONDS` | Yes | MinIO locally; private R2 bucket (no public access, strict CORS) in prod | MinIO local; separate staging/prod R2 buckets | Upload via presigned PUT → checksum verified → unauthenticated GET returns 403 |
| **Redis** (Upstash / local) | Celery broker, rate limits, short-lived cache | https://upstash.com | https://console.upstash.com | `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | Yes (async worker) | Local Redis 7 container; managed Redis for prod Celery worker | Docker Redis local; managed TLS Redis prod | Worker connects + processes ping/ingestion task idempotently |
| **LLM Provider** (OpenAI / Gemini / Anthropic / OpenRouter) | Explanations, tutor, topic map, question gen | https://platform.openai.com / https://ai.google.dev / https://console.anthropic.com | Provider API key console | `AI_PROVIDER_DEFAULT`, `AI_MODEL_DEFAULT`, `AI_MODEL_FAST`, plus chosen key (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, or `OPENROUTER_API_KEY`) | Yes (live AI) | API tier with **zero training on customer data**; explicit model version & spend cap | Synthetic test key in dev; budget-capped key in prod | Run provider health test + golden RAG citation eval |
| **Embedding Provider** | Semantic vectors for pgvector hybrid search | Same as LLM provider | Same as above | `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL`, `EMBEDDING_DIMENSION` | Yes (hybrid RAG) | Lock model + dimension before creating HNSW/IVFFlat index | Same model/dimension across envs | Ingest fixture → verify vector dimension matches schema & cosine search works |
| **LangSmith** (optional) | LLM/LangGraph tracing & evals | https://www.langchain.com/langsmith | https://smith.langchain.com | `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `LANGSMITH_REDACT_CONTENT` | No | Keep `LANGSMITH_TRACING=false` until PII/source redaction verified | Off by default locally | Inspect trace confirms no raw source text/secrets |
| **Sentry** (optional) | Error monitoring (web + API + worker) | https://sentry.io | https://sentry.io/signup/ | `SENTRY_DSN`, `NEXT_PUBLIC_SENTRY_DSN`, `SENTRY_ENVIRONMENT` | Recommended (prod) | Scrub headers, bodies, prompts, and signed URLs in `before_send` | Disabled in local dev | Trigger synthetic error → verify redacted event arrives |
| **Vercel** | Next.js web app hosting & preview envs | https://vercel.com | https://vercel.com/new | Configured in Vercel project dashboard | Yes (prod) | Root dir `apps/web`; preview deployments for PRs | Local `pnpm dev`; Vercel preview/prod | Deployed landing + authenticated shell loads with TLS & CSP headers |
| **API/Worker Container Host** | FastAPI + Celery worker hosting | https://railway.app / https://render.com / https://fly.io | Provider dashboard | All server-side vars from `.env.example` | Yes (prod) | Two services (API + Worker) from separate Dockerfiles; health probe `/api/v1/health` | Local Docker/uvicorn; staging/prod containers | `/api/v1/health` & `/api/v1/health/ready` return 200 |
| **QStash** (optional alt) | HTTP-based durable queue (per PDRD ADR-004) | https://upstash.com/docs/qstash | https://console.upstash.com | `QSTASH_TOKEN`, `QSTASH_CURRENT_SIGNING_KEY`, `QSTASH_NEXT_SIGNING_KEY` | No (Celery+Redis is Tech Stack baseline) | Only adopt if replacing Celery+Redis | Not needed in local dev | N/A unless selected |

---

## 3. Owner Decisions Tracker (from PDRD ADRs + Discovery Conflicts)

| ADR / ID | Decision Required | Recommended Default | Alternatives | Blocks Phase | Status |
|---|---|---|---|---|---|
| **BRAND-01** | Brand identity conflict | **Evergreen/Teal/Navy** (`#153D33`, `#1B9B7A`, `#14263B`, `#263B52`, `Inter`) + supplied 4-petal logo | Keep starter Violet/Cyan | Phase 1 UI | CONFIGURED (Approved) |
| **GIT-01** | Isolated Git repo in `KIVO Code/` | Dedicated `git init` inside `KIVO Code/` (separate from parent `.git`) | Keep untracked | CI/CD & PRs | CONFIGURED (Done) |
| **ADR-001** | Primary LLM provider & fallback | **Groq (`openai/gpt-oss-120b` primary, `openai/gpt-oss-20b` fast)** + **OpenRouter (`openai/gpt-4o-mini` automatic fallback)** behind provider-neutral LangChain gateway | OpenAI, Anthropic, Gemini | Phase 3 live AI | VERIFIED (Live POC) |
| **ADR-002** | Embedding model & vector dimension | **OpenAI `text-embedding-3-small` (1536 dims)** | Gemini `text-embedding-004` | Phase 2 indexing | OWNER ACTION REQUIRED (same OpenAI key) |
| **ADR-003** | Cloud deployment host & region (India latency vs data rules) | **Vercel** (web) + **Neon** (Postgres, `ap-southeast-1` / Mumbai if available) + **Railway/Render** (API+worker) | AWS `ap-south-1` (Mumbai), GCP `asia-south1`, Fly.io `bom` | Phase 7 deploy | Can postpone to Phase 6 |
| **ADR-004** | Async queue system | **Celery + Redis** (matches Updated Tech Stack & existing `apps/worker`) | Upstash QStash (HTTP callbacks) | Phase 2 workers | Recommended locked (confirm) |
| **ADR-005** | Production object storage | **Cloudflare R2** (S3-compatible, zero egress) + **MinIO** locally | AWS S3 (`ap-south-1`), Backblaze B2 | Phase 7 deploy | Can postpone to Phase 6 |
| **ADR-006** | Authentication mode | **`AUTH_MODE=poc` (no Clerk login wall)** — auto-provisions persistent POC owner in Neon Postgres; optional `AUTH_MODE=clerk` retained in backend | Full Clerk multi-user auth | Phase 1 | CONFIGURED (No Clerk for POC) |
| **ADR-007** | Upload & processing limits (R1) | **25 MB max file**, **150 PDF pages / 100 slides**, **50 files/workspace**, **3 concurrent jobs/workspace**; PDF, DOCX, PPTX only | Stricter (10 MB / 50 pages) or higher | Phase 2 upload | CONFIGURED (Approved) |
| **ADR-008** | Retention & deletion defaults | Retain while active; **30-day soft tombstone** for backup replay; **7-day export link expiry** (signed URL download 5 min); **180-day redacted security logs** | Custom policy after Indian counsel review | Pilot gate G4 | Can postpone to Pilot |
| **ADR-009** | Scanned PDF OCR in Release 1 | **Text-layer PDF/DOCX/PPTX only in R1**; flag scanned PDFs as `PARTIAL`/`LOW_TEXT_LAYER_NEEDS_OCR` clearly | Add Tesseract/cloud OCR adapter in R1 | Phase 2 ingestion | CONFIGURED (Approved) |
| **ADR-011** | Default UI theme | **Dark Navy Canvas (`#14263B`) default**, plus persistent **Light Canvas (`#F6F9F7`) toggle** | Light theme default | Phase 1 UI | CONFIGURED (Approved) |
| **REPO-01** | Keep existing starter monorepo layout (`apps/web`, `apps/api`, `apps/worker`) | **Yes** — preserve & extend existing `apps/web`, `apps/api`, `apps/worker`, add `packages/` only when shared | Restructure into `workers/` top-level | Phase 1 | Recommended locked |
| **DB-01** | Canonical table naming (`sources`/`source_versions`/`source_segments` vs starter `knowledge_items`/`knowledge_chunks`) | Align schema cleanly to **PDRD v1.0** (`sources`, `source_versions`, `source_segments`, `claims`, `claim_evidence`, etc.) via **Alembic** | Keep starter table names | Phase 1 DB | Recommended locked |

---

## 4. Owner Action Tracker (Step-by-Step)

| Item | Action Required | Who | Why Needed | Exact Steps | Info to Provide (Never paste secrets in chat!) | Can Proceed Without You? | Status |
|---|---|---|---|---|---|---|---|
| 1 | Approve Brand, Theme, Repo & Stack Decisions (Section 3) | Owner | Resolves doc conflicts before Phase 1 coding | Answer the Grill Me prompt questions | Selected options | Yes (safe defaults documented) | OWNER ACTION REQUIRED |
| 2 | Create Clerk Dev application & populate `.env` | Owner | Enables real sign-in, JWT verification & user sync | 1. Go to https://dashboard.clerk.com → Create Application (Email + Google). 2. Copy Publishable Key, Secret Key, Issuer URL & JWKS URL into local `apps/web/.env.local` and `apps/api/.env` (never commit!). | Confirm "Clerk Dev configured" (do NOT paste secret keys in chat) | Yes — backend uses fail-closed JWKS verifier + automated test RS256 fixtures | OWNER ACTION REQUIRED |
| 3 | Confirm LLM & Embedding provider + add key to local `.env` | Owner | Live RAG, topic map, tutor & question generation | 1. Pick provider (confirm zero-training terms). 2. Create a spend-capped API key. 3. Set in local `.env`. | Confirm provider/model choice only | Yes — provider-neutral gateway + deterministic test double for unit/CI tests | OWNER ACTION REQUIRED |
| 4 | Start Docker Desktop locally | Owner (if stopped) | Runs Postgres+pgvector, Redis, and MinIO locally | Launch Docker Desktop; I will run `docker compose -f infra/docker-compose.yml up -d` | Confirm Docker Desktop running | Partially (unit tests run with SQLite/mocks; RLS tests require real Postgres) | NOT STARTED |
| 5 | Create dedicated GitHub repository | Owner | Remote backup, PR reviews & GitHub Actions CI | Create private repo `kivo` on github.com; add remote once `KIVO Code/` has its own `.git` | Repo URL | Yes | OWNER ACTION REQUIRED |
| 6 | Provision Neon Postgres, Cloudflare R2, Upstash Redis, Vercel, API host | Owner | Staging & production deployment (Phase 7) | Sign up via links in Section 2.2; create staging & prod resources | Confirm readiness at Phase 7 | Yes (all local dev uses Docker) | NOT STARTED |
| 7 | Legal / DPDP Act 2023 & CERT-In counsel review | Owner + Counsel | Required before real-user pilot (G4) & public launch | Review Privacy Notice, Terms, vendor DPAs, retention ADR-008 & CERT-In 180-day log scope | Counsel sign-off date | Yes (not needed for dev) | NOT STARTED |
| 8 | Trademark / domain clearance for "Kivo" | Owner | Public launch requirement (Brand Guidelines p.16) | Search trademark registry & secure primary domain | Selected domain | Yes | NOT STARTED |

---

## 5. What I Can Build Right Now Without Waiting on Credentials
- Complete Evergreen/Teal/Navy design system tokens, brand assets (`logo.png`, `Favicon.png`), Inter typography, accessible shadcn/ui shell, landing page & Studio navigation (matching Kivo Brand Guidelines v1.0 & PDRD).
- Alembic migrations + SQLAlchemy 2.x models implementing the full R1 PDRD schema with PostgreSQL RLS policies, non-owner app role setup, and transaction-scoped `SET LOCAL` context.
- Clerk JWKS JWT verifier (fail-closed) + internal user UUID mapping + workspace RBAC (`owner`/`editor`/`viewer`) + full pytest integration & security test suite (using real ephemeral RS256 JWKS test fixtures).
- Private S3/MinIO storage service, short-lived presigned URLs, upload validation (extension, MIME, magic bytes, zip-bomb/size limits, checksum, opaque keys), durable Celery ingestion worker (PDF/DOCX/PPTX with page/slide coordinates).
- Hybrid retrieval (PostgreSQL FTS + pgvector), server-issued citation resolver, Claim/Evidence Inspector, provider-neutral AI gateway (LangChain + LangGraph where stateful), prompt-injection boundary, cost/usage tracking, and evaluation harness.
- Full Learn Studio vertical slice (Subjects, editable Topic Map, skippable Diagnostic, deterministic Learning Plan heuristic, Hint-first Tutor + direct-answer override, validated Practice Question bank, Misconception classifier, Spaced Review scheduler, honest Progress view, PDF/DOCX export, and Settings/Privacy deletion workflow).
