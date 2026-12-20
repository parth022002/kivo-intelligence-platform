# KIVO — Troubleshooting Guide

| Symptom | Likely Cause | Fix |
|---|---|---|
| `501 AUTH_NOT_CONFIGURED` on API routes | `CLERK_JWKS_URL` or `CLERK_ISSUER` missing | Populate Clerk server env vars in `.env` (see `docs/OWNER_INPUTS_AND_API_CHECKLIST.md`). |
| `401 INVALID_AUTHORIZED_PARTY` | Token `azp` claim doesn't match `CLERK_AUTHORIZED_PARTIES` | Add your frontend origin (e.g. `http://localhost:3000`) to `CLERK_AUTHORIZED_PARTIES`. |
| `uv pip install` / wheel build fails on Python 3.15 | Host default `python` is 3.15 | Use `uv venv --python 3.12 apps\api\.venv` (already configured). |
| `docker info` fails to connect | Docker Desktop is stopped | Start Docker Desktop, then run `docker compose -f infra/docker-compose.yml up -d`. |
| `400 LOW_TEXT_LAYER_NEEDS_OCR` / `partial` status | PDF page has <40 selectable chars (scanned image) | Expected in R1 (`OCR_ENABLED=false`). Upload text-layer PDF or export searchable PDF. |
| `pnpm install` very slow or stalls on Windows | OneDrive syncing `node_modules` | Pause OneDrive sync temporarily or move project folder out of OneDrive if needed. |
| Tutor returns `EVIDENCE_EXCERPT` instead of full answer | No live LLM key configured | Add free-tier `GROQ_API_KEY` or `OPENROUTER_API_KEY` to `.env.local` to enable live LangChain/LangGraph tutoring. |
| `pytest` returns `ModuleNotFoundError: tests` | Missing `__init__.py` | Import fixtures via `from conftest import ...` (already fixed). |
