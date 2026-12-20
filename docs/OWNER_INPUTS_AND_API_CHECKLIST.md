# KIVO — Remaining Owner Security & Optional Actions

> **Live & Verified Production URLs**
> - **Frontend (Vercel):** `https://kivo-weld-sigma.vercel.app` (`11/11` routes `200 OK`, Neon Realtime `200 OK`)
> - **Backend API (Render):** `https://kivo-intelligence-platform.onrender.com` (CORS preflight `200 OK`, Neon `kivo_app` `NOBYPASSRLS`, R2 `kivo`, Upstash Redis, Groq/OpenRouter all live)
>
> **All 9 phases (0–8) are complete and live verified.** Only the dashboard-only security/optional items below remain.

Last updated: 2026-12-20

| # | Item | Priority | Exact Action Required |
|---|---|---|---|
| 1 | **Disable Public `r2.dev` Access (SECURITY)** | **`HIGH PRIORITY`** | Live probe confirmed uploaded objects are publicly readable at `pub-*.r2.dev` (`status=200 exposed=True`). Disable **Public Development URL** in **Cloudflare R2 → `kivo` → Settings**. |
| 2 | **Cloudflare R2 CORS Policy** | `RECOMMENDED` | In **Cloudflare R2 → `kivo` → Settings → CORS Policy**, allow `GET`, `PUT`, `HEAD` from `https://kivo-weld-sigma.vercel.app` and `http://localhost:3000` (needed for direct browser presigned uploads). |
| 3 | **Rotate Keys Shared in Chat** | `RECOMMENDED` | Rotate **Cloudflare** token, **Neon** `neondb_owner` password, **Groq** key, **OpenRouter** key, **Upstash** token, and **LangSmith** key in their dashboards, then update `.env.local` + Render/Vercel env vars. |
| 4 | **Confirm `NEXT_PUBLIC_APP_URL` on Vercel** | `OPTIONAL` | Confirm `NEXT_PUBLIC_APP_URL=https://kivo-weld-sigma.vercel.app` (no trailing slash). |
| 5 | **Reload & Authorize Upstash MCP** | `OPTIONAL` | Reload Antigravity and complete the Upstash OAuth browser sign-in prompt. |
| 6 | **Fresh LangSmith API Key** | `OPTIONAL` | Current key returned `403 Forbidden` on US & EU endpoints (`LANGSMITH_TRACING=false`). Replace in `.env.local` / Render only if you want redacted live traces. |
| 7 | **Optional Celery Worker on Render** | `OPTIONAL` | Only if offloading heavy background jobs: create a Render Background Worker (`Root Directory: apps/worker`, `Runtime: Docker`) using the same env vars as `.env.render`. |
| 8 | **Legal & Privacy Counsel Sign-Off** | `BEFORE PUBLIC LAUNCH` | Drafts are ready in `docs/legal/` (DPDP Act 2023 / CERT-In). Have licensed Indian counsel fill entity/Grievance Officer details and approve before public users. |
