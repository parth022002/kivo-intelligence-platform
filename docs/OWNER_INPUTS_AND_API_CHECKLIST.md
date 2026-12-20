# KIVO — Owner Inputs & API Configuration Checklist

> **Security rule:** NEVER put real API keys, database passwords, private tokens, or credentials in this file or commit them to Git. Store real secrets only in local ignored `.env.local` or your cloud secret manager.

Last updated: 2026-12-20

## Legend
- `VERIFIED` — Connected, configured, and proven working live.
- `NOT NEEDED (POC)` — Not required for the current POC scope.
- `OWNER ACTION REQUIRED` — Needs your account, key, setup, or approval.
- `OPTIONAL` — Nice-to-have enhancement; does not block running KIVO.

---

## 1. Accounts & Services Status

| Service | Provider | Status | Notes |
|---|---|---|---|
| **Source Control & CI** | GitHub (`parth022002/kivo-intelligence-platform`) | **VERIFIED** | `main` branch pushed; GitHub Actions CI active |
| **PostgreSQL + pgvector** | Neon (`wispy-voice-79767101`, `production`) | **VERIFIED** | PG 18.7, `vector 0.8.7`, migrations `0001`–`0004`, 32 `FORCE RLS` tables, `NOBYPASSRLS` proof passed |
| **Live Queries / Realtime** | Neon Realtime (`preview.realtime: true`) | **VERIFIED** | Non-RLS `platform_status_events` table streaming live over WebSocket |
| **Redis (Cache / Rate Limit / Queue)** | Upstash Redis (`KIVO`, `f265f981-3d68-4091-bdf2-87d4f0267c64`) | **VERIFIED** | REST (`PONG`), TLS `rediss://` (`PING`), `/api/v1/health/ready` `"redis": "up"` |
| **Primary LLM** | Groq (`openai/gpt-oss-120b` / `openai/gpt-oss-20b`) | **VERIFIED** | 609ms live response; LangGraph tutor E2E `[S1] p. 1` passed |
| **Fallback LLM** | OpenRouter (`openai/gpt-4o-mini`) | **VERIFIED** | 2.1s live response; automatic failover proven live |
| **Authentication (Clerk)** | Disabled (`AUTH_MODE=poc`) | **NOT NEEDED (POC)** | `@clerk/nextjs` removed; single POC owner persists in Neon Postgres |
| **Private Object Storage** | MinIO (local) / **Cloudflare R2** (cloud) | **OWNER ACTION REQUIRED** (for cloud/binary persistence) | Parsed text segments already save in Neon Postgres; add R2 only to persist original binary files in the cloud |
| **Frontend Hosting** | **Vercel** | **OWNER ACTION REQUIRED** (for public URL) | Root dir: `apps/web`; copy `NEXT_PUBLIC_API_BASE_URL`, `NEON_REALTIME_URL`, `NEON_REALTIME_SECRET`, `UPSTASH_REDIS_REST_*` |
| **Backend & Worker Hosting** | **Railway / Render / Fly.io** | **OWNER ACTION REQUIRED** (for public URL) | Deploy `apps/api/Dockerfile` & `apps/worker/Dockerfile` with `.env.local` vars |
| **Dense Embeddings (`pgvector`)** | OpenAI `text-embedding-3-small` (1536 dims) | **OPTIONAL** | Retrieval currently works via lexical search; add `OPENAI_API_KEY` only if you want dense semantic embeddings |
| **Error Monitoring / Tracing** | Sentry / LangSmith | **OPTIONAL** | Keep `LANGSMITH_TRACING=false` until PII/source redaction verified |
| **Production DB Role (`kivo_app`)** | Neon role (`NOBYPASSRLS`) | **OWNER ACTION REQUIRED** (before real users) | Create non-owner login role for `DATABASE_URL`; keep `neondb_owner` in `DATABASE_URL_UNPOOLED` for migrations |
| **Malware Scanning** | ClamAV container | **OPTIONAL (Pilot Gate)** | Needed before opening uploads to public untrusted users |
| **Legal / Privacy Review** | Indian counsel (DPDP Act / CERT-In) | **OWNER ACTION REQUIRED** (before public launch) | Not needed for internal POC |
| **Trademark & Custom Domain** | Domain registrar + registry | **OPTIONAL** (before public launch) | Required before public branding |

---

## 2. Recommended Security Action (Since Secrets Were Shared in Chat)
Rotate these 4 credentials in their respective dashboards whenever convenient and update only your local `.env.local` and cloud secret managers:
1. **Neon** `neondb_owner` password (https://console.neon.tech)
2. **Groq** API key (https://console.groq.com/keys)
3. **OpenRouter** API key (https://openrouter.ai/keys)
4. **Upstash** Redis token (https://console.upstash.com)

---

## 3. Environment Variable Classification (Safe Reference — No Values)

| Visibility | Variables |
|---|---|
| **Public (Browser)** | `NEXT_PUBLIC_APP_URL`, `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_SENTRY_DSN`, `NEXT_PUBLIC_ENABLE_*_STUDIO` |
| **Server-Only Non-Secret** | `APP_ENV`, `AUTH_MODE`, `AI_PROVIDER_DEFAULT`, `AI_MODEL_DEFAULT`, `AI_MODEL_FAST`, `AI_PROVIDER_FALLBACK`, `AI_MODEL_FALLBACK`, `NEON_BRANCH`, `NEON_BRANCH_ID`, `STORAGE_REGION`, `STORAGE_BUCKET`, `MAX_UPLOAD_BYTES`, `OCR_ENABLED` |
| **Private Secrets** | `DATABASE_URL`, `DATABASE_URL_UNPOOLED`, `NEON_REALTIME_SECRET`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, `REDIS_URL`, `UPSTASH_REDIS_REST_TOKEN`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `JOB_SIGNING_SECRET`, `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY` |

---

## 4. What Is Already Working Right Now Without Providing Anything Else
- Landing page (`/`), Home (`/app`), Workspaces (`/workspaces`), Knowledge Vault (`/vault`), Kivo Learn Studio (`/learn`), Settings & Privacy (`/settings`), Security (`/security`), and honest `Planned` pages (`/research`, `/insight`, `/case`).
- Create/list/delete workspaces persisted directly in **Neon Postgres** (no Clerk login wall).
- Upload text-layer PDF, DOCX, and PPTX with full validation (MIME, magic bytes, macro block, zip-bomb cap, SHA-256) and coordinate-preserving parsing (`LOW_TEXT_LAYER_NEEDS_OCR` warnings for scanned pages).
- Permission-aware hybrid search, server-issued `[S1]` Citation Resolver, Evidence Inspector, and **live Groq (`openai/gpt-oss-120b`) + OpenRouter (`openai/gpt-4o-mini`) fallback** LangGraph hint-first tutoring.
- Deterministic learning heuristics (priority planner, mastery gate ≥5 attempts / ≥2 sessions, UTC spaced review 1/3/7/14/30d, 7-code misconceptions) and PDF/DOCX exports.
- Live **Upstash Redis** REST & TLS connectivity (`"redis": "up"`).
- Live **Neon Realtime** WebSocket status streaming against `platform_status_events`.
