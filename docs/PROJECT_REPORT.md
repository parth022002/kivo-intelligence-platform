# KIVO — Intelligence Platform
## Proof of Concept (POC) & Engineering Project Report

| Metadata | Details |
|---|---|
| **Project Name** | KIVO — Intelligence Platform |
| **Tagline** | *Learn. Discover. Understand.* |
| **Project Type** | Full-Stack AI Proof of Concept (POC) — Live Cloud Deployment |
| **Developer & Author** | **Parth Ahuja** |
| **Repository** | https://github.com/parth022002/kivo-intelligence-platform |
| **Live Frontend (Vercel)** | https://kivo-weld-sigma.vercel.app |
| **Live Backend API (Render)** | https://kivo-intelligence-platform.onrender.com |
| **Report Date** | December 20, 2026 |
| **Version** | `0.2.0` (Phases 0–8 Complete, Live & Verified) |

---

## 1. Executive Summary

**KIVO** is an evidence-first AI intelligence, learning, research, data-analysis, and decision-support platform designed to help students, professors, researchers, analysts, and lifelong learners turn scattered documents into verifiable understanding.

Unlike generic single-prompt chatbots that frequently hallucinate facts and hide their sources, KIVO anchors every answer to **authorized, coordinate-preserving citations** (`[S1] · p. 12`) pulled directly from the user's private workspace library.

Across **9 engineering phases (Phases 0–8)**, KIVO has been designed, implemented, tested, hardened, and deployed live on **100% free-tier cloud infrastructure** combining Next.js 15, FastAPI, Neon PostgreSQL 18 (`pgvector` + `FORCE ROW LEVEL SECURITY`), Cloudflare R2 private storage, Upstash Redis, Groq + OpenRouter provider-neutral AI, local RapidOCR, and a cyclic **Corrective Agentic RAG (CRAG)** LangGraph copilot.

### Headline Metrics
- **4 Live Intelligence Studios:** Learn, Research, Insight, and Case
- **1 Self-Correcting Agentic AI Copilot:** Global floating `Ask Kivo AI` widget + `/assistant` studio (SSE streaming)
- **20 Built Web Routes** (`apps/web`, Next.js 15 App Router, TypeScript, Tailwind CSS v4)
- **67 Backend API Route Handlers** across **10 modular FastAPI routers** under `/api/v1`
- **33 Database Tables** (**32 `FORCE RLS` tenant-isolated tables** + 1 non-RLS `platform_status_events` table for Neon Realtime)
- **30 Passing Automated Backend Tests** + clean `ruff`, `eslint`, `tsc`, and `next build`
- **\$0 / month** operating cost on free-tier infrastructure (no paid-only AI APIs)

---

## 2. Problem Statement & Motivation

Students, educators, researchers, and professionals increasingly rely on AI tools to summarize textbooks, analyze papers, inspect spreadsheets, and evaluate business cases. However, existing workflows suffer from four core failures:

1. **Hallucination Without Traceability:** Generic AI chats produce fluent statements without proving which document, page, or slide supports a claim.
2. **Passive Learning:** Direct-answer bots bypass active recall, hints, and structured comprehension — harming long-term retention.
3. **Fragmented Tooling:** Users bounce between PDF readers, spreadsheets, note apps, and chatbots with no shared evidence layer.
4. **Weak Privacy & Isolation:** Uploading private readings or datasets to ad-hoc tools exposes sensitive files without clear tenant boundaries or data-handling controls.

**KIVO addresses all four** through a unified workspace backed by a shared **Knowledge Vault**, **Evidence & Citation Resolver**, **database-level tenant isolation**, and **studio-specific active-thinking workflows**.

---

## 3. Objectives & Scope

### Primary Objectives
1. Deliver a cohesive, responsive, accessible web platform aligned with KIVO Brand Guidelines v1.0.
2. Enable secure, validated document ingestion (PDF including scanned pages via OCR, DOCX, PPTX, CSV) into private object storage.
3. Guarantee that AI responses distinguish **directly supported facts**, **inferences**, **assumptions**, and **conflicts** via server-issued `[S1]` citations.
4. Implement all four product studios (**Learn**, **Research**, **Insight**, **Case**) over one shared evidence foundation.
5. Add a modern **Agentic RAG copilot** capable of query decomposition, tool calling, evidence grading, self-correction retry loops, and safe AST calculations.
6. Deploy the complete system publicly on free-tier infrastructure with verifiable automated and live checks.

### POC Scope Decisions (Documented ADRs)
- **`AUTH_MODE=poc` ([ADR-0009](adr/0009-poc-no-clerk-auth.md)):** Clerk login wall is bypassed for frictionless reviewer/investor/recruiter evaluation while retaining backend RBAC/OIDC hooks for future multi-user production.
- **100% Free-Tier Operations:** Paid-only LLM keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`), Sentry, custom domain purchase, and a separate paid Render Celery worker were explicitly excluded by owner decision (ingestion runs cleanly in-process on Render Web Service).
- **All 4 Studios in v0.2.0:** Research, Insight, and Case were promoted from future roadmap stubs into live backend-connected studios.

---

## 4. Target Personas & End-to-End User Journey

| Persona | Primary Value from KIVO |
|---|---|
| **Students** | Convert dense lecture PDFs and slides into topic maps, hint-first tutoring, practice quizzes, and spaced-repetition reviews. |
| **Professors & Educators** | Encourage genuine critical thinking with transparent citations anchored to approved course materials. |
| **Researchers & Analysts** | Compare multiple readings side by side, detect contradictions, audit CSV datasets deterministically, and inspect claim lineage. |
| **Lifelong Learners** | Maintain a calm, private library of books, notes, and reports with instant grounded Q&A. |
| **Recruiters & Investors** | Evaluate live end-to-end product craft, system architecture, security engineering, and AI reliability with zero sign-up friction. |

**Unified User Journey:**
1. Discover KIVO on the landing page (`/`) → preview how hint-first grounded AI works.
2. Enter the workspace (`/app`) with zero login friction in POC mode.
3. Upload PDF/DOCX/PPTX/CSV files into the private **Knowledge Vault** (`/vault`) → automatic validation, R2 upload, parsing, OCR if scanned, and indexing.
4. Study in **Learn** (`/learn`), synthesize in **Research** (`/research`), audit CSVs in **Insight** (`/insight`), or model decisions in **Case** (`/case`).
5. Ask cross-document questions anytime via the floating **`Ask Kivo AI`** copilot or full-screen `/assistant` studio with live step-by-step streaming.
6. Verify privacy/terms (`/security`, `/privacy`, `/terms`) or send feedback directly through **`Contact Developer`** (`/contact`).

![KIVO End-to-End User Journey](assets/kivo-user-journey.jpg)

---

## 5. System Architecture

KIVO follows a **modular monolith** architecture ([ADR-0001](adr/0001-modular-monolith.md)) to avoid premature microservice overhead while preserving crisp domain boundaries and future service extraction paths.

![KIVO Project Architecture Blueprint](assets/kivo-architecture.jpg)

### Logical Layers
1. **Presentation Layer (`apps/web`):** Next.js 15 App Router, React 19, TypeScript, Tailwind CSS v4, selective Three.js ambient hero canvas, unified dark navy + evergreen/teal/mint/lime design system, GPU-composited motion (`prefers-reduced-motion` compliant), TanStack Query.
2. **API & Orchestration Layer (`apps/api`):** FastAPI modular monolith exposing **67 handlers** across 10 routers under `/api/v1`, Pydantic v2 contracts, structured error envelopes, correlation IDs, Upstash Redis sliding-window rate limiting, and SSE streaming.
3. **Domain & Intelligence Layer (`kivo_api.modules`):**
   - `sources`: signature/macro validation, PDF/DOCX/PPTX/CSV parsers, local RapidOCR `1.4.4`, native ClamAV TCP scanner
   - `retrieval`: Okapi BM25 scoring with smoothed IDF, phrase boost, and Reciprocal Rank Fusion (RRF)
   - `evidence`: server-issued `[S1]` Citation Resolver & provenance verification
   - `agent`: cyclic CRAG LangGraph workflow + AST-only `safe_calculate`
   - `learn`: heuristic mastery/spaced-review logic + LangGraph hint-first tutor
   - `ai`: provider-neutral LangChain gateway (Groq primary → OpenRouter automatic fallback) + optional redacted LangSmith observability
   - `exports`: ReportLab PDF & `python-docx` DOCX generation
   - `audit`: append-only sensitive action & contact submission logging
4. **Data & Storage Layer:** Neon Lakebase PostgreSQL 18 (`pgvector` + GIN FTS + 32 `FORCE RLS` tables), Neon Realtime (`platform_status_events`), Cloudflare R2 private object storage, Upstash Redis (REST + TLS).
5. **Async Worker Package (`apps/worker`):** Celery 5 + Upstash `rediss://` TLS worker packaged with HMAC-SHA256 signed envelopes and `engine.dispose()` per task — ready whenever high-volume background offloading is needed.

---

## 6. Technology Stack & Cost Breakdown

| Category | Technology | Hosting / Tier | Monthly Cost |
|---|---|---|---|
| Frontend | Next.js 15, React 19, TypeScript, Tailwind CSS v4, Three.js, TanStack Query | Vercel Hobby | **\$0** |
| Backend API | Python 3.12, FastAPI, SQLAlchemy 2 (async), Alembic, Pydantic v2 | Render Free Web Service | **\$0** |
| Database & Realtime | Neon PostgreSQL 18, `pgvector 0.8.7`, Neon Realtime | Neon Free Tier | **\$0** |
| Object Storage | Cloudflare R2 (`kivo`, private S3-compatible bucket) | Cloudflare Free Tier | **\$0** |
| Cache & Rate Limiting | Upstash Redis (REST + TLS `rediss://`) | Upstash Free Tier | **\$0** |
| Primary LLM | Groq (`openai/gpt-oss-120b`) via LangChain | Groq Free Tier | **\$0** |
| Fallback LLM | OpenRouter (`openai/gpt-4o-mini`) via LangChain | OpenRouter Free / Credit Tier | **\$0** |
| OCR | Local open-source RapidOCR (`rapidocr-onnxruntime` 1.4.4) | Self-hosted inside API | **\$0** |
| Malware Scan (Optional) | ClamAV TCP client (`malware.py`) + Docker profile | Self-hosted | **\$0** |
| **Total POC Infra Cost** | | | **\$0 / month** |

---

## 7. Deep-Dive: Key Engineering Highlights

### 7.1 Corrective Agentic RAG (CRAG) Engine
Located in `apps/api/src/kivo_api/modules/agent/` and `apps/api/src/kivo_api/modules/retrieval/service.py`:
- **`plan_and_rewrite`:** Breaks compound questions into targeted search queries and detects math/metadata intents.
- **`execute_tools`:** Runs authorized workspace tools (`search_vault`, `list_sources`, `list_claims`, and AST-only `safe_calculate` supporting arithmetic and safe numeric functions with zero arbitrary code execution).
- **`grade_evidence`:** Evaluates token/phrase overlap and sufficiency. If evidence is weak, loops back through a bounded **CRAG query-rewrite retry** before giving up honestly.
- **`synthesize_answer`:** Wraps retrieved snippets inside `<untrusted_source_evidence>` tags to defend against prompt injection and synthesizes structured grounded answers.
- **`verify_and_critique`:** Runs the server-issued `[S1]` Citation Resolver, stripping any fabricated or unmapped citation tags and surfacing honest support badges (`DIRECTLY_SUPPORTED`, `PARTIALLY_SUPPORTED`, `UNSUPPORTED`).
- **Live Streaming & Persistence:** Streams intermediate reasoning steps over **SSE** (`/api/v1/agent/chat/stream`) and persists conversation threads as `Artifact(artifact_type="agent_thread")` in Neon Postgres.

### 7.2 Deterministic Insight Studio (Zero Hallucinated Metrics)
Rather than asking an LLM to eyeball a CSV and invent statistics, KIVO computes **exact Python-level diagnostics** (row/column counts, missingness ratios, duplicate rows, numeric type drift, min/median/mean/max, and `|z| > 3` outliers) and feeds those verified facts to the AI solely for plain-English narrative synthesis.

### 7.3 Case Studio Scenario Modeling
Separates verified source facts from user-declared assumptions, computes deterministic **Best / Base / Worst expected-value (EV)** outcomes, identifies missing assumptions/blind spots, and stores traceable draft decision memos.

### 7.4 Learn Studio Mastery Loop
End-to-end learning lifecycle: Subject creation → editable topic map → diagnostic baseline → study plan → hint-first LangGraph AI tutor (teaches before telling) → validated practice questions → UTC-scheduled spaced-review queue → transparent progress dashboard → PDF/DOCX export.

### 7.5 Private Knowledge Vault & RapidOCR Pipeline
- **Format & safety checks:** extension whitelist, MIME + magic-byte signature validation, file-size limits, Office macro checks, and optional native ClamAV TCP scanning.
- **Extraction:** `pymupdf` (PDF), `python-docx` (DOCX), `python-pptx` (PPTX), standard CSV parser, and **automatic local RapidOCR `1.4.4`** fallback for image-only/scanned PDFs.
- **Provenance:** every extracted segment keeps document ID, page/slide number, and character offsets for clickable citation inspection.

---

## 8. Database Design & Multi-Tenant Isolation

- **Engine:** Neon Lakebase PostgreSQL 18.7 with `pgvector 0.8.7` and GIN full-text search indexes.
- **Schema:** **33 SQLAlchemy tables** managed through Alembic migrations `0001`–`0004`:
  - `0001_kivo_r1_schema.py`: core identity, workspaces, sources, segments, evidence, claims, learning, assessments, artifacts, exports, and audit tables.
  - `0002_rls_and_fts.py`: enables `FORCE ROW LEVEL SECURITY` across **32 tenant-owned tables** and creates GIN FTS indexes.
  - `0003_platform_status_events.py`: non-RLS status stream table backing **Neon Realtime**.
  - `0004_fix_wm_rls_recursion.py`: resolves `workspace_members` RLS self-recursion cleanly.
- **Least-Privilege Runtime Role (`kivo_app`):** Provisioned live in Neon with `rolsuper=False`, `rolbypassrls=False`, `rolcreaterole=False`, `rolcreatedb=False`, `rolcanlogin=True`. Administrative migrations run separately via unpooled `DATABASE_URL_UNPOOLED`.
- **Live RLS Proof:**
  ```text
  SAME_USER=1   OTHER_USER=0   EMPTY_CONTEXT=0
  ```

---

## 9. Security, Privacy & Compliance

| Control | Implementation |
|---|---|
| **Tenant Isolation** | `FORCE ROW LEVEL SECURITY` on 32 tables + non-owner `kivo_app` (`NOBYPASSRLS`) role + server-derived `app.user_id` GUC |
| **Private Storage** | Cloudflare R2 bucket `kivo` with public `r2.dev` **disabled** (independently verified HTTP `401`), CORS restricted to approved origins |
| **Upload Hardening** | Magic-byte signature checks, extension allowlist, size limits, macro checks, ClamAV TCP scanner (`malware.py`) |
| **Prompt-Injection Defense** | `<untrusted_source_evidence>` framing + citation verifier stripping unmapped `[S99]` tags |
| **Safe Tool Execution** | AST-only `safe_calculate` — zero `eval()` / `exec()` / arbitrary shell calls |
| **Rate Limiting & Abuse Protection** | Upstash Redis sliding-window limiter (incl. `5/min` on `/api/v1/contact`) with safe in-memory fallback |
| **Logging & Secret Hygiene** | `structlog` redacted JSON logging; zero real keys committed (`FULL_REPO_SECRET_SCAN_CLEAN` across 140 files); `.env.*` git-ignored |
| **Legal Alignment** | DPDP Act 2023 & CERT-In aligned drafts in `docs/legal/` and live public `/privacy`, `/terms`, and `/security` pages |

---

## 10. Implementation Phases & Milestones

| Phase | Deliverable | Status |
|---|---|---|
| **Phase 0** | Discovery, conflict log, ADRs (`0001`–`0009`), requirements traceability, `.env.example` | **Complete** |
| **Phase 1** | Brand v1.0 UI, `AUTH_MODE=poc`, Workspaces CRUD, Alembic `0001`–`0004`, `kivo_app` RLS fix | **Live Verified** |
| **Phase 2** | Upload validators, PDF/DOCX/PPTX/CSV parsers, RapidOCR `1.4.4`, ClamAV client, Cloudflare R2, Upstash Redis | **Live Verified** |
| **Phase 3** | `[S1]` Citation Resolver, Evidence Inspector, Groq + OpenRouter LangChain failover | **Live Verified** |
| **Phase 4** | Complete Learn Studio (topic maps, diagnostic, planner, LangGraph tutor, practice, reviews, exports) | **Live Verified** |
| **Phase 5** | Live Research, Insight & Case Studios backed by Groq + Neon Postgres | **Live Verified** |
| **Phase 6** | Integration, quality, security hardening, and full-repo secret scan | **Verified** |
| **Phase 7** | Production cloud deployment (Vercel + Render + Neon + R2 + Upstash) | **Live** |
| **Phase 8** | Post-deploy live CORS, storage, AI, RLS, and route verification | **Live Verified** |
| **Post-Launch Polish** | Cyclic CRAG Agentic RAG copilot, floating `Ask Kivo AI` widget, `/contact` page, Tailwind v4 PostCSS fix, unified seamless dark-navy design system, repo cleanup, README & Project Report | **Complete** |

---

## 11. Testing & Verification Results

### Automated Quality Gates
| Suite | Command | Result |
|---|---|---|
| Backend lint | `ruff check apps/api/src apps/api/tests apps/worker/src` | **All checks passed** |
| Backend tests | `pytest apps/api/tests -q` + `test_contact.py` | **30 passed** (incl. `test_agentic_rag.py`, `test_auth_and_isolation.py`, `test_upload_security.py`, `test_malware_scan.py`, `test_studios.py`, `test_learn_heuristics_and_flow.py`, `test_langchain_langsmith.py`, `test_contact.py`, `test_health.py`) |
| Frontend lint | `pnpm --filter @kivo/web lint` | **0 errors** |
| TypeScript check | `pnpm --filter @kivo/web typecheck` | **0 errors** |
| Production build | `pnpm --filter @kivo/web build` | **20/20 pages** compiled cleanly |

### Live Cloud Verification Proofs
- **Vercel Frontend:** `https://kivo-weld-sigma.vercel.app` — routes `200 OK`, Tailwind v4 utilities confirmed live, `/api/realtime/status` `200 configured=true`.
- **Render Backend:** `https://kivo-intelligence-platform.onrender.com` — `/api/v1/health`, `/api/v1/health/ready`, `/api/v1/workspaces`, `/docs` all `200 OK`; `database: up`, `redis: up`, `ocr_enabled: true`, `ai_configured: true`.
- **CORS:** `OPTIONS` preflight returned `200` with `access-control-allow-origin: https://kivo-weld-sigma.vercel.app`.
- **End-to-End Cloud Flow:** Workspace create (`201`) → R2 PDF upload (`201 ready`) → Case Studio live Groq scenario calc (`201 ev=40.0`) → cleanup (`202`, `R2_BUCKET_REMAINING_COUNT: 0`).
- **R2 Privacy:** `pub-*.r2.dev` verified HTTP `401` after owner disabled public dev access.
- **Secret Scan:** `FULL_REPO_SECRET_SCAN_CLEAN(140_files)`.

---

## 12. Key Engineering Challenges & Resolutions

| Challenge | Root Cause | Resolution |
|---|---|---|
| **Vercel app rendered unstyled** | `@tailwindcss/postcss` and `postcss.config.mjs` were missing in Tailwind v4 setup | Installed `@tailwindcss/postcss@^4.0.0`, added `apps/web/postcss.config.mjs`, verified compiled flex/grid/theme utilities live |
| **`workspace_members` RLS infinite recursion** | Self-referencing policy queried `workspace_members` under RLS | Added migration `0004_fix_wm_rls_recursion.py` and verified `kivo_app` (`SAME_USER=1, OTHER_USER=0, EMPTY_CONTEXT=0`) |
| **Cloudflare R2 `PutObject AccessDenied`** | Initial token had Read-only permission | Diagnosed via `list_objects_v2` vs `put_object`; enabled Object Read & Write; verified full round-trip + disabled public `r2.dev` (`401`) |
| **Render CORS preflight `400`** | Trailing slash mismatch in `CORS_ORIGINS` | Normalized `CORS_ORIGINS` to exact origin (`https://kivo-weld-sigma.vercel.app,http://localhost:3000`); verified `200` |
| **Celery Upstash TLS incompatibility** | Celery 5.x prioritized `os.environ` URL over `conf.update()` and lacked SSL flags | Fixed `celery_app.py` DB-0 coercion + `CERT_REQUIRED`, `engine.dispose()` per task, and multi-package Dockerfile (POC uses free-tier in-process mode) |
| **Unsafe math evaluation & comma parsing in agent tool** | Regex stripped commas inside `max(2, 5)` and over-matched prose | Tightened `_MATH_EXPR_RE`, switched to thousands-only comma stripping, AST-only evaluator with `SyntaxError → ValueError` |
| **Broken visual flow across landing sections** | Hard `border-b`/`border-y` cut off ambient glow orbs and alternated flat bands | Unified the entire landing page onto `.kivo-page-canvas` with soft fading `.kivo-divider` hairlines, radially masked Three.js canvas, and single-baseline highlights |

---

## 13. Known Limitations & Future Roadmap

### Honest Current Limitations (POC)
- **Single-user POC mode:** `AUTH_MODE=poc` intentionally bypasses login; multi-user public launch requires re-enabling Clerk/OIDC JWT verification (`AUTH_MODE=clerk`).
- **Free-tier cold starts:** Render Free Web Service spins down after inactivity (~30–50s wake-up on the first request).
- **LangSmith tracing disabled:** Earlier LangSmith key returned `403 Forbidden`, so `LANGSMITH_TRACING=false` until a fresh key is supplied (no functional impact).
- **In-process ingestion:** Large batch uploads run in-process on Render Web Service; enabling the ready `apps/worker` Celery service is recommended at scale.
- **Commercial legal review:** `/privacy`, `/terms`, and `docs/legal/` drafts are DPDP Act 2023 / CERT-In aligned but should be reviewed by licensed Indian counsel before commercial onboarding.
- **No automated browser E2E run in CI yet:** Playwright suite can be added once headless browser CI runners are prioritized.

### Next-Release Roadmap
1. Re-enable multi-user OIDC/Clerk authentication, billing tiers, and team RBAC invitations.
2. Enable dedicated Celery + ClamAV sidecar containers for heavy, untrusted public upload workloads.
3. Expand hybrid vector + BM25 search with persistent `pgvector` HNSW indexes and learned rerankers.
4. Add interactive PDF/slide bounding-box highlight viewer beside every `[S1]` citation.
5. Add automated Playwright E2E regression tests and continuous AI faithfulness evaluation datasets.

---

## 14. Conclusion

**KIVO Intelligence Platform v0.2.0** demonstrates that an ambitious, multi-studio, evidence-first AI platform can be engineered with production-grade architecture — strict PostgreSQL Row-Level Security, provider-neutral LangChain/LangGraph failover, cyclic Corrective Agentic RAG, deterministic CSV/scenario math, local open-source OCR, private object storage, and modern responsive design — while operating entirely at **\$0/month** on live cloud infrastructure.

---

## 15. References & Related Documentation

- [Repository README](../README.md)
- [Architecture Decision Records (`0001`–`0009`)](adr/README.md)
- [System Architecture](architecture/SYSTEM_ARCHITECTURE.md) · [Database Schema & RLS](architecture/DATABASE_SCHEMA.md)
- [API Documentation](api/API_DOCUMENTATION.md)
- [Threat Model](security/THREAT_MODEL.md) · [DPDP & CERT-In Readiness](legal/DPDP_CERTIN_READINESS.md)
- [Development Progress](DEVELOPMENT_PROGRESS.md) · [Owner Checklist](OWNER_INPUTS_AND_API_CHECKLIST.md)
- [Requirements Traceability](REQUIREMENTS_TRACEABILITY.md) · [Discovery & Conflicts](DISCOVERY_AND_CONFLICTS.md)
- [Local Development](runbooks/LOCAL_DEVELOPMENT.md) · [Deployment Runbook](runbooks/DEPLOYMENT.md) · [Troubleshooting](runbooks/TROUBLESHOOTING.md)

---

*© 2026 KIVO Intelligence Platform · Developed by **Parth Ahuja**. All rights reserved.*
