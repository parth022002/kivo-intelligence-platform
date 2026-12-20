# Local Development Runbook

## 1. Prerequisites
- Node.js 22+ & pnpm 9.15+
- Python 3.12 (via `uv` — do NOT use Python 3.15)
- Docker Desktop (for local PostgreSQL 16 + pgvector, Redis 7, MinIO)

## 2. Environment Files
Copy `.env.example` to `.env.local` (root) and `apps/web/.env.local`. Fill in your free-tier `GROQ_API_KEY` / `OPENROUTER_API_KEY` and Neon / Upstash settings (no Clerk or paid API keys required in POC mode).

## 3. Start Local Infrastructure
```powershell
docker compose -f infra/docker-compose.yml up -d
```

## 4. Run Database Migrations (Owner role)
```powershell
cd apps/api
.venv\Scripts\alembic.exe upgrade head
```

## 5. Run API, Worker, and Web
```powershell
# Terminal 1 — FastAPI
apps\api\.venv\Scripts\uvicorn.exe kivo_api.main:app --reload --port 8000

# Terminal 2 — Celery Worker (once Redis is running)
cd apps/worker
..\api\.venv\Scripts\celery.exe -A kivo_worker.celery_app:celery_app worker --loglevel=INFO

# Terminal 3 — Next.js Web
pnpm --filter @kivo/web dev
```

## 6. Run Tests & Static Checks
```powershell
apps\api\.venv\Scripts\pytest.exe apps\api\tests -v
apps\api\.venv\Scripts\ruff.exe check apps\api\src apps\api\tests
pnpm --filter @kivo/web typecheck
pnpm --filter @kivo/web lint
pnpm --filter @kivo/web build
```
