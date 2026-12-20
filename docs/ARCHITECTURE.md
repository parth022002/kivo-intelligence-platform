# KIVO System Architecture

Browser → Next.js → FastAPI → domain modules → PostgreSQL / Redis / private object storage. Long-running ingestion, parsing, indexing, and evaluation run in workers. AI calls go through a provider-neutral gateway and use only authorized workspace context.

## Layers
1. Experience: Next.js App Router, React, TypeScript, Tailwind, accessible UI.
2. API/application: FastAPI, request validation, business workflows, authorization.
3. Domain: identity/workspaces, Knowledge Vault, evidence, learning, assessment, competence.
4. Intelligence: parsing, chunking, embeddings, retrieval, grounded generation, evaluation.
5. Data: PostgreSQL, pgvector, Redis, private S3-compatible storage.
6. Workers: ingestion, indexing, embeddings, scheduled revision and reports.
7. Operations: CI/CD, secrets, logs, traces, metrics, backups, alerts.

## Constraints
- Start with a modular monolith; extract services only when justified.
- PostgreSQL is the source of truth.
- Every tenant-owned record is workspace-scoped.
- Backend authorization is authoritative; frontend route guards are not security controls.
- Use short-lived signed URLs for direct object uploads/downloads.
- Persist source references and chunk offsets for citation traceability.
- Version prompts, models, embeddings, and ingestion pipelines.
- Make ingestion idempotent and retry-safe.

## Deployment direction
Web: Vercel. API/workers: managed Python hosting. Database: Neon PostgreSQL + pgvector. Cache/queue: Upstash or managed Redis. Storage: Cloudflare R2 or another private S3-compatible service. Validate data residency, cost, and reliability before final vendor selection.
