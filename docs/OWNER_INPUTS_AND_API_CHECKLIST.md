# KIVO — Pending Owner Actions Checklist

> **Live URLs**
> - **Frontend (Vercel):** `https://kivo-weld-sigma.vercel.app`
> - **Backend API (Render):** `https://kivo-intelligence-platform.onrender.com`
>
> All completed engineering, integration, database, storage, AI, and deployment steps have been removed. Only **owner dashboard actions** remain.

Last updated: 2026-12-20

| # | Item | Priority | Exact Action Required |
|---|---|---|---|
| 1 | **Fix CORS on Render (Unblocks Vercel → Render API)** | **`DO NOW (15 sec)`** | In Render (`kivo-intelligence-platform`) → **Environment**, set:<br>• `APP_BASE_URL=https://kivo-weld-sigma.vercel.app`<br>• `API_BASE_URL=https://kivo-intelligence-platform.onrender.com`<br>• `CORS_ORIGINS=https://kivo-weld-sigma.vercel.app,http://localhost:3000`<br>Click **Save Changes** (auto-restarts). Live probe confirmed `CORS_PREFLIGHT 400 acao=null` until this is updated. |
| 2 | **Update `NEXT_PUBLIC_APP_URL` on Vercel** | `DO NOW` | In Vercel → Settings → Environment Variables, confirm `NEXT_PUBLIC_APP_URL=https://kivo-weld-sigma.vercel.app`. |
| 3 | **Disable Public `r2.dev` Access (SECURITY)** | **`HIGH PRIORITY`** | Live probe confirmed uploaded objects are publicly readable at `pub-*.r2.dev` (`status=200 exposed=True`). Disable **Public Development URL** in **Cloudflare R2 → `kivo` → Settings**. |
| 4 | **Cloudflare R2 CORS Policy** | `DO NOW` | In **Cloudflare R2 → `kivo` → Settings → CORS Policy**, allow `GET`, `PUT`, `HEAD` from `https://kivo-weld-sigma.vercel.app` and `http://localhost:3000`. |
| 5 | **Rotate Keys Shared in Chat** | `RECOMMENDED` | Rotate **Cloudflare** token, **Neon** `neondb_owner` password, **Groq** key, **OpenRouter** key, **Upstash** token, and **LangSmith** key in their dashboards, then update `.env.local` + Render/Vercel env vars. |
| 6 | **Reload & Authorize Upstash MCP** | `OPTIONAL` | Reload Antigravity and complete the Upstash OAuth browser sign-in prompt. |
| 7 | **Fresh LangSmith API Key** | `OPTIONAL` | Current key returned `403 Forbidden` on US & EU endpoints (`LANGSMITH_TRACING=false`). Replace in `.env.local` / Render only if you want redacted live traces. |
| 8 | **Optional Celery Worker on Render** | `OPTIONAL` | Only if offloading heavy background jobs: create a Render Background Worker (`Root Directory: apps/worker`, `Runtime: Docker`) using the same env vars as `.env.render`. |
| 9 | **Legal & Privacy Counsel Sign-Off** | `BEFORE PUBLIC LAUNCH` | Drafts are ready in `docs/legal/` (DPDP Act 2023 / CERT-In). Have licensed Indian counsel fill entity/Grievance Officer details and approve before public users. |
