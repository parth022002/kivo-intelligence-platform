# KIVO — Pending Owner Actions & API Checklist

> **Security rule:** NEVER put real API keys, database passwords, account tokens, or secrets in this file or commit them to Git. Paste real values only into your git-ignored `.env.local` or your cloud secret manager.
>
> All completed/verified items and paid-only API keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`) have been removed. This file lists **only what is still pending** on the free-tier POC stack.

Last updated: 2026-12-20

---

## 1. Pending Now — Credentials & Security (Requires Your Account Login)

| # | Item | Status | Exact Action Required | Env Vars / Location |
|---|---|---|---|---|
| 1 | **Cloudflare R2 API Keys** | `OWNER ACTION REQUIRED` | In Cloudflare Dashboard → **R2 Object Storage** → **Manage R2 API Tokens**, create an **Object Read & Write** token scoped only to the `kivo` bucket. Keep the bucket **private** (no `r2.dev` public access). Paste the credentials directly into `.env.local`. | `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY` (endpoint, region `auto`, bucket `kivo` already set) |
| 2 | **Cloudflare R2 CORS Policy** | `OWNER ACTION REQUIRED` | In Cloudflare R2 → bucket **`kivo`** → **Settings** → **CORS Policy**, paste the JSON rule allowing `PUT`, `GET`, and `HEAD` from `http://localhost:3000` (and your Vercel URL later). | Cloudflare R2 Dashboard |
| 3 | **Rotate Keys Shared in Chat** | `OWNER ACTION REQUIRED` | Rotate the credentials pasted in chat in their dashboards and update `.env.local` + cloud env vars: **Neon** `neondb_owner` password (https://console.neon.tech), **Groq** API key (https://console.groq.com/keys), **OpenRouter** API key (https://openrouter.ai/keys), **Upstash** Redis token (https://console.upstash.com), and **LangSmith** key (https://smith.langchain.com). | `.env.local` + cloud env vars |
| 4 | **Reload & Authorize Upstash MCP** | `OWNER ACTION REQUIRED` | Reload Antigravity and complete the Upstash OAuth browser sign-in when prompted (leave read-only off if you want MCP to create/update resources). | Antigravity MCP (`upstash`) |
| 5 | **LangSmith API Key Returns `403 Forbidden`** | `BLOCKED (403)` | Current key in `.env.local` returned HTTP `403 Forbidden` on both US (`api.smith.langchain.com`) and EU (`eu.api.smith.langchain.com`) endpoints (`/sessions`, `/workspaces`, `POST /runs`). `LANGSMITH_TRACING` is kept `false`. Create a fresh Personal API Key with Tracing enabled in https://smith.langchain.com (Settings → API Keys), save it to `.env.local`, and re-test. | `LANGSMITH_API_KEY`, `LANGSMITH_TRACING=true` |

---

## 2. Pending — Public Deployment (Free Tiers Available)

| # | Item | Status | Exact Action Required | Required Env Vars / Setup |
|---|---|---|---|---|
| 6 | **Frontend Hosting (Vercel)** | `OWNER ACTION REQUIRED` | Connect GitHub repo `parth022002/kivo-intelligence-platform` with root directory **`apps/web`**. | `NEXT_PUBLIC_APP_URL`, `NEXT_PUBLIC_API_BASE_URL`, `NEON_REALTIME_URL`, `NEON_REALTIME_SECRET`, `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` |
| 7 | **Backend API Hosting (Render / Fly.io / Railway)** | `OWNER ACTION REQUIRED` | Deploy `apps/api/Dockerfile` as a web service and set `CORS_ORIGINS` / `APP_BASE_URL` to your live Vercel URL. Generate a strong `JOB_SIGNING_SECRET` (`openssl rand -hex 32`). | All server secrets from `.env.local` + `APP_ENV=production`, `CORS_ORIGINS`, `APP_BASE_URL`, `API_BASE_URL`, `JOB_SIGNING_SECRET` |
| 8 | **Background Worker Hosting** | `OWNER ACTION REQUIRED` | Deploy `apps/worker/Dockerfile` using the same Neon, Upstash Redis, R2, and Groq/OpenRouter env vars as the API. | `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `JOB_SIGNING_SECRET`, `STORAGE_*`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` |

---

## 3. Pending — Optional Free-Tier Enhancements (Not Blocking POC)

| # | Item | Status | Exact Action Required | Env Vars |
|---|---|---|---|---|
| 9 | **Error Tracking (Sentry Free Dev Tier)** | `OPTIONAL` | Create a free Sentry project for frontend & API error capture. | `SENTRY_DSN`, `NEXT_PUBLIC_SENTRY_DSN` |
| 10 | **OCR for Scanned PDFs** | `OPTIONAL` | Only needed if you want to extract text from image-only / scanned PDFs (`OCR_ENABLED` is currently `false`). | Owner approval + open-source OCR (e.g. Tesseract) |

---

## 4. Pending — Before Real Users / Public Launch

| # | Item | Status | Exact Action Required |
|---|---|---|---|
| 11 | **Dedicated `kivo_app` (`NOBYPASSRLS`) Neon Role** | `OWNER ACTION REQUIRED` | Create a non-owner Postgres login role without `BYPASSRLS` in Neon and point `DATABASE_URL` to it. Keep `neondb_owner` only in `DATABASE_URL_UNPOOLED` for Alembic migrations. |
| 12 | **Multi-User Auth (Clerk Free Tier)** | `FUTURE / PROD ONLY` | Only if switching beyond single-user POC (`AUTH_MODE=poc` → `AUTH_MODE=clerk`). |
| 13 | **Malware Scanning (ClamAV)** | `PILOT GATE` | Add open-source ClamAV container scanning before allowing untrusted public file uploads. |
| 14 | **Legal & Privacy Review** | `PUBLIC LAUNCH GATE` | Indian counsel review for DPDP Act / CERT-In compliance and privacy/terms copy. |
| 15 | **Custom Domain & Trademark Check** | `PUBLIC LAUNCH GATE` | Purchase domain, bind to Vercel + API, and clear KIVO brand trademark before public marketing. |
| 16 | **Future Studios (Research / Insight / Case)** | `POST-R1 ROADMAP` | Currently honest `Planned` preview routes behind `NEXT_PUBLIC_ENABLE_*_STUDIO=false`. |

---

## Secrets Reference (Names Only — Never Commit Values)

- **Still empty / needed in `.env.local`:** `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY`
- **Needs valid key to enable tracing:** `LANGSMITH_API_KEY` (`LANGSMITH_TRACING=false` until fixed)
- **Optional free-tier empty:** `SENTRY_DSN`, `NEXT_PUBLIC_SENTRY_DSN`
- **Deployment-only new secret:** `JOB_SIGNING_SECRET` (generate with `openssl rand -hex 32`)
