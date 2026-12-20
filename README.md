<div align="center">

<img src="docs/assets/kivo-banner.png" alt="KIVO Intelligence Platform — Learn. Discover. Understand." width="100%" />

# KIVO — Intelligence Platform

**Learn. Discover. Understand.** — *An evidence-first AI learning, research, data-insight, and case-analysis platform grounded strictly in your private documents.*

[![Live Web App](https://img.shields.io/badge/Live%20App-Vercel-31b58d?style=for-the-badge&logo=vercel&logoColor=white)](https://kivo-weld-sigma.vercel.app)
[![Live API](https://img.shields.io/badge/API-Render%20%2F%20FastAPI-153d33?style=for-the-badge&logo=fastapi&logoColor=73d7b5)](https://kivo-intelligence-platform.onrender.com/docs)
[![Next.js 15](https://img.shields.io/badge/Next.js-15-0f1f30?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org)
[![PostgreSQL 18](https://img.shields.io/badge/Neon%20Postgres-18%20%2B%20pgvector-1b9b7a?style=for-the-badge&logo=postgresql&logoColor=white)](https://neon.tech)
[![LangGraph](https://img.shields.io/badge/AI-LangGraph%20CRAG-c7ea63?style=for-the-badge&logoColor=0f2922)](https://www.langchain.com/langgraph)

[**Try Live App**](https://kivo-weld-sigma.vercel.app) · [**Ask Kivo AI**](https://kivo-weld-sigma.vercel.app/assistant) · [**API Docs (OpenAPI)**](https://kivo-intelligence-platform.onrender.com/docs) · [**Project Report**](docs/PROJECT_REPORT.md) · [**Contact Developer**](https://kivo-weld-sigma.vercel.app/contact)

</div>

---

## Overview

Ordinary AI chatbots generate confident answers without proof — making it risky for students, educators, researchers, and analysts to trust or retain what they read.

**KIVO** replaces unverified chat with **one calm, private, evidence-backed workspace** combining:

- **4 connected intelligence studios:** **Learn**, **Research**, **Insight**, and **Case**
- **A self-correcting Agentic RAG copilot** (global floating **`Ask Kivo AI`** widget + dedicated `/assistant` studio)
- **A private Knowledge Vault** with signature-validated uploads, automatic local OCR for scanned PDFs, and coordinate-preserving citations (`[S1] · p. 12`)
- **Strict workspace isolation** enforced directly inside PostgreSQL via `FORCE ROW LEVEL SECURITY` on **32 tenant-scoped tables** using a non-owner `NOBYPASSRLS` runtime role (`kivo_app`)
- **100% free-tier cloud deployment** — zero paid AI APIs or mandatory billing walls required

---

## Screenshots & Diagrams

### Live Landing Page
<img src="docs/assets/kivo-landing-preview.jpg" alt="KIVO live landing page showcasing hero study assistant preview, four studios, audience cards, trust promises, Contact Developer CTA, and floating Ask Kivo AI chatbot" width="100%" />

> *Screenshot captured from the deployed Vercel app prior to the seamless-canvas divider and orb-flow polish in commit `b5ba118`.*

### System Architecture & User Journey Blueprints

| System Architecture Blueprint | End-to-End User Journey |
|---|---|
| <img src="docs/assets/kivo-architecture.jpg" alt="KIVO Project Architecture Blueprint" width="100%" /> | <img src="docs/assets/kivo-user-journey.jpg" alt="KIVO End-to-End User Journey" width="100%" /> |

> *Design blueprints above show the original multi-release specification. In the live POC, all 4 studios (**Learn**, **Research**, **Insight**, **Case**) are shipped and Clerk login is intentionally bypassed via `AUTH_MODE=poc` (see [ADR-0009](docs/adr/0009-poc-no-clerk-auth.md)).*

---

## Live Deployment

| Service | Platform | URL | Status |
|---|---|---|---|
| **Frontend Web App** | Vercel | https://kivo-weld-sigma.vercel.app | Live (`20/20` routes built) |
| **Backend API** | Render | https://kivo-intelligence-platform.onrender.com | Live (`67` route handlers) |
| **Interactive OpenAPI Docs** | Render (FastAPI) | https://kivo-intelligence-platform.onrender.com/docs | Live |
| **Health & Readiness** | Render | https://kivo-intelligence-platform.onrender.com/api/v1/health/ready | Live |
| **Agentic AI Copilot** | Vercel + Render | https://kivo-weld-sigma.vercel.app/assistant | Live (SSE streaming) |
| **Contact Developer Form** | Vercel + Render | https://kivo-weld-sigma.vercel.app/contact | Live (rate-limited `5/min`) |
| **Legal / Privacy / Terms** | Vercel | [`/privacy`](https://kivo-weld-sigma.vercel.app/privacy) · [`/terms`](https://kivo-weld-sigma.vercel.app/terms) · [`/security`](https://kivo-weld-sigma.vercel.app/security) | Live |

---

## Core Features

### 1. Four Connected Studios
| Studio | Route | What It Does |
|---|---|---|
| **Kivo Learn** | [`/learn`](apps/web/src/app/learn/page.tsx) | Subjects, editable topic maps, diagnostic assessments, study planner, hint-first **LangGraph AI tutor** with `[S1]` citations, practice engine, spaced-review queue, mastery tracking, and PDF/DOCX exports |
| **Kivo Research** | [`/research`](apps/web/src/app/research/page.tsx) | Cross-source comparison, agreement vs. contradiction synthesis, structured **Evidence Matrix**, caveats, and claim-to-passage lineage (`Claim` & `ClaimEvidence`) |
| **Kivo Insight** | [`/insight`](apps/web/src/app/insight/page.tsx) | Deterministic **CSV auditing** — missingness, duplicates, type drift, min/median/max, `|z| > 3` outlier detection, and plain-English AI summaries grounded in exact computed stats |
| **Kivo Case** | [`/case`](apps/web/src/app/case/page.tsx) | Separates verified facts from assumptions, computes Best / Base / Worst expected-value scenario math, highlights blind spots, and generates evidence-linked decision memos |

### 2. Self-Correcting Agentic RAG Copilot (`Ask Kivo AI`)
Available both as a **global floating button** (bottom-right on every page) and as a **full-page studio** at `/assistant`:
- **Cyclic LangGraph workflow:** `plan_and_rewrite` → `execute_tools` → `grade_evidence` → *(automatic CRAG query-rewrite retry if weak)* → `synthesize_answer` → `verify_and_critique`
- **Multi-query Okapi BM25 + Reciprocal Rank Fusion (RRF)** retrieval with smoothed IDF and phrase boost over authorized workspace passages only
- **Safe tools:** `search_vault`, `list_sources`, `list_claims`, and an **AST-only `safe_calculate`** evaluator (zero `eval()` / code execution)
- **Live Server-Sent Events (SSE)** streaming of each reasoning step, persisted threads (`Artifact`), and server-issued `[S1]` citation verification that strips unverified tags
- **Prompt-injection defense:** Retrieved text is wrapped inside `<untrusted_source_evidence>` boundaries so documents can never override system instructions

### 3. Private Knowledge Vault & Ingestion
- Accepts **PDF** (digital & scanned), **DOCX**, **PPTX**, and **CSV**
- Validates magic bytes/signatures, sizes, extensions, and macros before parsing
- **Local open-source RapidOCR `1.4.4`** extracts text from image-only / scanned PDFs automatically (`OCR_ENABLED=true`)
- **Native TCP ClamAV scanner** (`malware.py`) ready via Docker `--profile security`
- Stores files privately in **Cloudflare R2 (`kivo`)** — public `r2.dev` access is disabled (independently verified HTTP `401`) and CORS is restricted to approved origins

### 4. Privacy, Security & Multi-Tenancy
- **PostgreSQL Row-Level Security (`FORCE RLS`)** on **32 tenant tables** executed under non-owner **`kivo_app` (`NOBYPASSRLS`)** role (`SAME_USER=1, OTHER_USER=0, EMPTY_CONTEXT=0` live proof)
- **Upstash Redis sliding-window rate limiting** (with safe in-memory fallback)
- **Structured redacted logging (`structlog`)** and redacted **LangSmith** tracing support
- **DPDP Act 2023 & CERT-In aligned** public [`/privacy`](https://kivo-weld-sigma.vercel.app/privacy), [`/terms`](https://kivo-weld-sigma.vercel.app/terms), and [`docs/legal/`](docs/legal/) documentation
- **No paid API keys** (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` removed) and **zero secrets** in git

---

## Architecture

```mermaid
flowchart LR
    U[Browser / Mobile] --> W[Next.js 15 Web App<br/>Vercel · Tailwind v4 · Three.js]
    W -->|REST + SSE /api/v1| A[FastAPI Modular Monolith<br/>Render · Python 3.12]
    W -.->|/api/realtime/status| NR[Neon Realtime]

    subgraph Core["Shared Intelligence Core"]
      A --> R[CRAG Agentic RAG<br/>LangGraph + BM25/RRF]
      A --> E[Evidence & Citation<br/>Resolver]
      A --> V[Knowledge Vault<br/>Parsers + RapidOCR]
      A --> S[4 Studios<br/>Learn · Research · Insight · Case]
    end

    R --> G[AI Gateway<br/>Groq Primary → OpenRouter Fallback]
    V --> R2[(Cloudflare R2<br/>Private Bucket)]
    Core --> DB[(Neon Postgres 18<br/>pgvector · 32 FORCE RLS Tables)]
    Core --> RD[(Upstash Redis<br/>Rate Limit & Cache)]
```

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Next.js 15 (App Router), React 19, TypeScript 5.7, Tailwind CSS v4 (`@tailwindcss/postcss`), Lucide Icons, TanStack Query 5, Zod, Three.js (selective hero canvas), `@neon/realtime`, `@upstash/redis` |
| **Backend** | Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy 2.0 (async), Alembic (`0001`–`0004`), `structlog`, `httpx`, `reportlab`, `python-docx`, `python-pptx`, `pymupdf` |
| **AI & Retrieval** | LangChain (`langchain-core`, `langchain-openai`), LangGraph (cyclic CRAG + Learn Tutor), LangSmith (optional redacted observability), **Groq** (`openai/gpt-oss-120b` primary), **OpenRouter** (`openai/gpt-4o-mini` fallback), Okapi BM25 + RRF |
| **OCR & Security** | RapidOCR (`rapidocr-onnxruntime` 1.4.4), ClamAV TCP scanner (`malware.py`), AST-only math evaluator, HMAC-SHA256 worker envelopes, PostgreSQL `FORCE RLS` (`NOBYPASSRLS`) |
| **Database & Storage** | Neon Lakebase PostgreSQL 18 + `pgvector`, Neon Realtime, Cloudflare R2 (private S3-compatible object storage), Upstash Redis (REST + TLS `rediss://`) |
| **Optional Worker** | Celery 5 + Redis (`apps/worker`) — ready for offloading jobs; POC runs in-process on Render free tier |
| **Testing & Tooling** | Pytest, `pytest-asyncio`, `aiosqlite`, Ruff, MyPy, ESLint 9, TypeScript `tsc`, pnpm Workspaces, Docker, GitHub Actions CI |
| **Hosting (100% Free Tier)** | Vercel (Frontend), Render (Backend Web Service), Neon (Database & Realtime), Cloudflare R2 (Storage), Upstash (Redis) |

---

## Project Directory

```text
kivo-intelligence-platform/
├── .github/workflows/ci.yml       # Automated CI pipeline (lint, typecheck, tests)
├── apps/
│   ├── api/                       # FastAPI modular monolith (Python)
│   │   ├── alembic/versions/      # Migrations 0001–0004 (schema, RLS, FTS, recursion fix)
│   │   ├── src/kivo_api/
│   │   │   ├── api/v1/            # 10 routers (67 route handlers)
│   │   │   │   ├── agent.py       # CRAG Agentic RAG REST + SSE endpoints
│   │   │   │   ├── contact.py     # Contact Developer form (persisted + rate-limited)
│   │   │   │   ├── evidence.py    # Citation & evidence inspection
│   │   │   │   ├── exports.py     # PDF/DOCX exports
│   │   │   │   ├── health.py      # Liveness & readiness probes
│   │   │   │   ├── learn.py       # Learn Studio workflows
│   │   │   │   ├── sources.py     # Vault upload, OCR, parsing & management
│   │   │   │   ├── studios.py     # Research, Insight & Case studio endpoints
│   │   │   │   ├── users.py       # User profile & account lifecycle
│   │   │   │   └── workspaces.py  # Workspace CRUD & tenant context
│   │   │   ├── core/              # Config, DB, RLS authz, errors, logging, queue, rate_limit, R2 storage
│   │   │   ├── models/            # 33 SQLAlchemy tables (identity, sources, evidence, learning, platform)
│   │   │   └── modules/           # agent, ai, audit, evidence, exports, learn, retrieval, sources
│   │   ├── tests/                 # 9 pytest modules (30 passing tests incl. worker tests)
│   │   └── Dockerfile             # Production Render image (binds $PORT + RapidOCR OpenCV libs)
│   ├── web/                       # Next.js 15 App Router frontend
│   │   ├── public/brand/          # Official KIVO logo & favicon assets
│   │   └── src/
│   │       ├── app/               # 20 built routes (/, /app, /assistant, /learn, /research, /insight, /case, /vault, /workspaces, /settings, /contact, /security, /privacy, /terms)
│   │       ├── components/        # agent (chat + floating copilot), brand (logo + Three.js hero), realtime, shell, ui (primitives + Reveal)
│   │       ├── lib/               # api-client.ts, redis.ts, utils.ts
│   │       └── styles/kivo.css    # KIVO Brand Guidelines v1.0 design tokens
│   └── worker/                    # Optional Celery worker package (Upstash TLS-ready)
├── docs/
│   ├── assets/                    # Screenshots & architecture/journey diagrams for README
│   ├── adr/                       # Architecture Decision Records (0001–0009)
│   ├── api/                       # API documentation
│   ├── architecture/              # Implemented system architecture & DB schema/RLS
│   ├── legal/                     # DPDP Act 2023 & CERT-In drafts
│   ├── runbooks/                  # Local dev, deployment & troubleshooting guides
│   ├── security/                  # Threat model
│   ├── testing/                   # Test strategy
│   ├── PROJECT_REPORT.md          # Complete POC / Project Report
│   ├── OWNER_INPUTS_AND_API_CHECKLIST.md
│   ├── DEVELOPMENT_PROGRESS.md
│   ├── DISCOVERY_AND_CONFLICTS.md
│   └── REQUIREMENTS_TRACEABILITY.md
├── infra/                         # Docker Compose (incl. optional ClamAV security profile) & DB init SQL
├── .env.example                   # Safe placeholder environment variables
├── neon.ts                        # Neon project configuration
├── package.json                   # pnpm workspace scripts
└── pnpm-workspace.yaml
```

---

## Local Development

### Prerequisites
- **Node.js 20+** and **pnpm 9+**
- **Python 3.11–3.13**
- Cloud or local accounts for PostgreSQL (`DATABASE_URL`), Groq/OpenRouter (optional for AI), Cloudflare R2 (optional for persistent file storage), and Upstash Redis (optional for distributed rate limiting)

### Setup & Run
1. **Clone and copy environment template:**
   ```bash
   git clone https://github.com/parth022002/kivo-intelligence-platform.git
   cd kivo-intelligence-platform
   cp .env.example .env.local
   ```
   Fill in your credentials in `.env.local` (never commit `.env.local`).

2. **Install dependencies:**
   ```bash
   pnpm install
   python -m pip install -e "apps/api[dev]" -e "apps/worker[dev]"
   ```

3. **Run database migrations:**
   ```bash
   alembic -c apps/api/alembic.ini upgrade head
   ```

4. **Start the API (Terminal 1):**
   ```bash
   uvicorn kivo_api.main:app --reload --port 8000
   ```

5. **Start the frontend (Terminal 2):**
   ```bash
   pnpm --filter @kivo/web dev
   ```

- **Web App:** `http://localhost:3000`
- **API Docs:** `http://localhost:8000/docs`
- **Readiness:** `http://localhost:8000/api/v1/health/ready`

For Docker Compose (including optional ClamAV scanning via `--profile security`), see [`docs/runbooks/LOCAL_DEVELOPMENT.md`](docs/runbooks/LOCAL_DEVELOPMENT.md).

---

## Quality & Verification Summary

| Check | Result |
|---|---|
| **Backend Lint (`ruff check`)** | Clean — all checks passed |
| **Backend Tests (`pytest`)** | **30 tests passing** across API, Agentic RAG, studios, malware scanner, OCR, auth/RLS isolation, contact & LangSmith |
| **Frontend Lint (`eslint .`)** | 0 errors |
| **TypeScript (`tsc --noEmit`)** | 0 errors |
| **Next.js Production Build** | **20/20** routes compiled cleanly |
| **Live RLS Isolation (`kivo_app`)** | `SAME_USER=1`, `OTHER_USER=0`, `EMPTY_CONTEXT=0` |
| **Cloudflare R2 Privacy Probe** | `pub-*.r2.dev` returns HTTP `401` (private); authenticated `PUT`/`GET`/delete verified `200` |
| **Secret Hygiene** | `FULL_REPO_SECRET_SCAN_CLEAN` (140 files scanned, zero real keys committed) |

---

## Documentation Index

- **[Project / POC Report](docs/PROJECT_REPORT.md)** — Full executive, technical, security, testing, and deployment report
- [Owner Inputs & API Checklist](docs/OWNER_INPUTS_AND_API_CHECKLIST.md) — Live free-tier status (`DONE — 0 Pending Items`)
- [Development Progress](docs/DEVELOPMENT_PROGRESS.md) — Phase-by-phase milestone log
- [System Architecture](docs/architecture/SYSTEM_ARCHITECTURE.md) & [Database Schema & RLS](docs/architecture/DATABASE_SCHEMA.md)
- [API Documentation](docs/api/API_DOCUMENTATION.md)
- [Architecture Decision Records (`0001`–`0009`)](docs/adr/README.md)
- [Threat Model](docs/security/THREAT_MODEL.md) & [Legal / DPDP Drafts](docs/legal/DPDP_CERTIN_READINESS.md)
- [Requirements Traceability](docs/REQUIREMENTS_TRACEABILITY.md) & [Discovery & Conflicts](docs/DISCOVERY_AND_CONFLICTS.md)
- [Local Dev](docs/runbooks/LOCAL_DEVELOPMENT.md) · [Deployment](docs/runbooks/DEPLOYMENT.md) · [Troubleshooting](docs/runbooks/TROUBLESHOOTING.md) · [Test Strategy](docs/testing/TEST_STRATEGY.md)

---

## Contact & Attribution

Developed and engineered end to end by **Parth Ahuja**.

- **Feedback / Issues / Opportunities:** [Contact Developer](https://kivo-weld-sigma.vercel.app/contact)
- **GitHub:** [github.com/parth022002/kivo-intelligence-platform](https://github.com/parth022002/kivo-intelligence-platform)

---

<p align="center">
  © 2026 KIVO Intelligence Platform · Developed by <strong>Parth Ahuja</strong>. All rights reserved.
</p>
