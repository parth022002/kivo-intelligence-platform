# KIVO — Pending Owner Actions & API Checklist

> **Security rule:** NEVER put real API keys, database passwords, account tokens, or secrets in this file or commit them to Git. Paste real values only into your git-ignored `.env.local` or your cloud secret manager.
>
> All completed/verified items and paid-only API keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`) have been removed. This file lists **only what is still pending** on the free-tier POC stack.

Last updated: 2026-12-20

---

## 1. Pending Now — Credentials & Security (Requires Your Account Login)

| # | Item | Status | Exact Action Required | Env Vars / Location |
|---|---|---|---|---|
| 1 | **Cloudflare R2 Token Needs `Object Read & Write`** | `OWNER ACTION REQUIRED` | Credentials are saved in `.env.local` and **authenticated cleanly** (`list_objects_v2` on `kivo` → `200 OK, count=0`), but **`PutObject` returned `AccessDenied`**. In Cloudflare Dashboard → **R2 → Manage R2 API Tokens**, edit the token (or create a new one) to grant **`Object Read & Write`** scoped to bucket **`kivo`** only. | `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY` |
| 2 | **Disable Public `r2.dev` Access (SECURITY)** | `HIGH PRIORITY` | Public Development URL (`pub-*.r2.dev`) is currently enabled on `kivo`. Disable it in **R2 → `kivo` → Settings → Public Development URL** so private user files are never publicly readable. | Cloudflare R2 Dashboard |
| 3 | **Cloudflare R2 CORS Policy** | `OWNER ACTION REQUIRED` | In Cloudflare R2 → bucket **`kivo`** → **Settings** → **CORS Policy**, paste the JSON rule allowing `PUT`, `GET`, and `HEAD` from `http://localhost:3000` (and your Vercel URL later). | Cloudflare R2 Dashboard |
| 4 | **Rotate Keys Shared in Chat** | `OWNER ACTION REQUIRED` | Rotate the credentials pasted in chat in their dashboards and update `.env.local` + cloud env vars: **Cloudflare** API/R2 token, **Neon** `neondb_owner` password (https://console.neon.tech), **Groq** API key (https://console.groq.com/keys), **OpenRouter** API key (https://openrouter.ai/keys), **Upstash** Redis token (https://console.upstash.com), and **LangSmith** key (https://smith.langchain.com). | `.env.local` + cloud env vars |
| 5 | **Reload & Authorize Upstash MCP** | `OWNER ACTION REQUIRED` | Reload Antigravity and complete the Upstash OAuth browser sign-in when prompted (leave read-only off if you want MCP to create/update resources). | Antigravity MCP (`upstash`) |
| 6 | **LangSmith API Key Returns `403 Forbidden`** | `BLOCKED (403)` | Current key in `.env.local` returned HTTP `403 Forbidden` on both US (`api.smith.langchain.com`) and EU (`eu.api.smith.langchain.com`) endpoints (`/sessions`, `/workspaces`, `POST /runs`). `LANGSMITH_TRACING` is kept `false`. Create a fresh Personal API Key with Tracing enabled in https://smith.langchain.com (Settings → API Keys), save it to `.env.local`, and re-test. | `LANGSMITH_API_KEY`, `LANGSMITH_TRACING=true` |

---

## 2. Pending — Public Deployment (Free Tiers Available)

| # | Item | Status | Exact Action Required | Required Env Vars / Setup |
|---|---|---|---|---|
| 7 | **Frontend Hosting (Vercel)** | `OWNER ACTION REQUIRED` | Connect GitHub repo `parth022002/kivo-intelligence-platform` with root directory **`apps/web`**. | `NEXT_PUBLIC_APP_URL`, `NEXT_PUBLIC_API_BASE_URL`, `NEON_REALTIME_URL`, `NEON_REALTIME_SECRET`, `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` |
| 8 | **Backend API Hosting (Render / Fly.io / Railway)** | `OWNER ACTION REQUIRED` | Deploy `apps/api/Dockerfile` as a web service and set `CORS_ORIGINS` / `APP_BASE_URL` to your live Vercel URL. Generate a strong `JOB_SIGNING_SECRET` (`openssl rand -hex 32`). | All server secrets from `.env.local` + `APP_ENV=production`, `CORS_ORIGINS`, `APP_BASE_URL`, `API_BASE_URL`, `JOB_SIGNING_SECRET` |
| 9 | **Background Worker Hosting** | `OWNER ACTION REQUIRED` | Deploy `apps/worker/Dockerfile` using the same Neon, Upstash Redis, R2, and Groq/OpenRouter env vars as the API. | `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`, `JOB_SIGNING_SECRET`, `STORAGE_*`, `GROQ_API_KEY`, `OPENROUTER_API_KEY` |

---

## 3. Pending — Before Real Users / Public Launch

| # | Item | Status | Exact Action Required |
|---|---|---|---|
| 10 | **Legal & Privacy Counsel Sign-Off** | `DRAFTED — SIGN-OFF` | Draft Privacy Notice, Terms of Service, and DPDP Act / CERT-In readiness matrix are completed in `docs/legal/`. Have licensed Indian counsel fill entity/Grievance Officer placeholders and approve before public launch. |

---

## Secrets Reference (Names Only — Never Commit Values)

- **Saved in `.env.local` (needs `Object Read & Write`):** `STORAGE_ACCESS_KEY_ID`, `STORAGE_SECRET_ACCESS_KEY`
- **Needs valid key to enable tracing:** `LANGSMITH_API_KEY` (`LANGSMITH_TRACING=false` until fixed)
- **Deployment-only new secret:** `JOB_SIGNING_SECRET` (generate with `openssl rand -hex 32`)
