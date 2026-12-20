# KIVO — Production Status & Remaining Pre-Commercial Note

> **Live Production URLs**
> - **Frontend (Vercel):** `https://kivo-weld-sigma.vercel.app` (including public `/privacy` and `/terms` pages)
> - **Backend API (Render):** `https://kivo-intelligence-platform.onrender.com` (CORS verified, Neon `kivo_app` `NOBYPASSRLS`, private R2 `kivo`, Upstash Redis, Groq/OpenRouter)
>
> **All 9 phases (0–8) are live.** Security items 1–6 below were reported completed by the owner (`r2.dev` independently verified returning HTTP `401`!).

Last updated: 2026-12-20

## Completed Owner Items
1. **Disable Public `r2.dev` Access** — Owner completed; **live-verified HTTP `401` (private)**.
2. **Cloudflare R2 CORS Policy** — Owner completed.
3. **Rotate Keys Shared in Chat** — Owner completed *(Render health verified `200`, `database: up`, `redis: up`, `ai_configured: true`)*.
4. **Confirm `NEXT_PUBLIC_APP_URL` on Vercel** — Owner completed.
5. **Reload & Authorize Upstash MCP** — Owner completed.
6. **Fresh LangSmith API Key** — Owner completed *(note: Render `/api/v1/health` still shows `langsmith.enabled: false`; set `LANGSMITH_TRACING=true` + the fresh `LANGSMITH_API_KEY` on Render if you want live redacted traces from Render)*.

## Fixed & Ready
7. **Render Celery Worker (`apps/worker/Dockerfile` + `celery_app.py` + `tasks.py`)** — Fixed 3 root-cause bugs:
   - Installs local `kivo-api` from repo root + `libglib2.0-0 libgl1` for RapidOCR (previous Dockerfile couldn't find `kivo-api` on PyPI).
   - Configures Upstash `rediss://` TLS (`ssl.CERT_REQUIRED`) and coerces `/1`/`/2` DB indexes to `/0`.
   - Calls `await engine.dispose()` after each `asyncio.run()` task to prevent closed-event-loop errors.
   - **Exact Render settings:** Service Type = **Background Worker** *(note: Render requires a paid instance for Background Workers — free tier only runs Web Services)*, **Root Directory = *(blank / repo root)***, **Dockerfile Path = `apps/worker/Dockerfile`**, Environment = same vars as `.env.render`.

## Published Legal Transparency Pages
8. **Public `/privacy` and `/terms` routes** are now published inside KIVO (`https://kivo-weld-sigma.vercel.app/privacy` and `/terms`), aligned with KIVO's actual implemented architecture & DPDP Act 2023. *(Pre-commercial notice: have a licensed Indian advocate approve final entity/Grievance Officer details before broad commercial launch.)*
