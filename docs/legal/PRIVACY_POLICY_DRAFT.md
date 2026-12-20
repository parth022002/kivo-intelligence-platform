# KIVO Intelligence Platform — Privacy Notice (DRAFT)

> **Important notice:** This is an engineering **DRAFT** aligned with the Digital Personal Data Protection Act, 2023 (DPDP Act, India) and KIVO's actual implemented architecture. It is **not** formal legal advice and must be reviewed and signed off by licensed Indian legal counsel before public launch.

**Last updated:** 2026-12-20
**Data Fiduciary:** `[LEGAL ENTITY NAME PLACEHOLDER]`
**Grievance Officer:** `[NAME & EMAIL PLACEHOLDER]`

---

## 1. What Personal & Workspace Data We Process
- **Account identifiers:** Display name, email, and external identity ID (currently single-owner POC mode: `poc@kivo.local`; multi-user deployments may enable Clerk).
- **User-uploaded sources:** PDF, DOCX, PPTX, and CSV files uploaded into your private workspaces, extracted text segments (including local RapidOCR text for scanned PDFs), and checksum metadata.
- **Learning & Studio outputs:** Subjects, topics, diagnostics, tutor turns, practice attempts, spaced-review records, research briefs, CSV audit snapshots, and case memos.
- **Security & audit logs:** Redacted HTTP correlation IDs, RBAC outcomes, upload/delete actions, and usage counts (never raw document text, prompts, signed URLs, or passwords).

## 2. Lawful Purposes
- Providing workspace-isolated Knowledge Vault, Evidence Intelligence, Learn, Research, Insight, and Case Studio workflows requested by you.
- Enforcing security, preventing abuse/malware (ClamAV when enabled), maintaining audit trails, and computing deterministic progress/review schedules.
- We do **not** sell your personal data or train our own foundation models on your private documents.

## 3. Data Processors & Infrastructure
| Service | Purpose | Notes |
|---|---|---|
| **Neon (PostgreSQL + pgvector)** | Primary database & row-level isolated storage | `FORCE ROW LEVEL SECURITY` on all 32 tenant tables |
| **Cloudflare R2** | Private S3-compatible object storage for uploaded files | Must remain private (signed URLs only; disable `r2.dev`) |
| **Upstash Redis** | Cache, rate limiting, and background job broker | TLS encrypted |
| **Groq / OpenRouter** | AI text generation for Tutor, Research, Insight, and Case | Only matched `<untrusted_source_evidence>` passages sent; review each provider's current data-retention terms before uploading sensitive data |
| **LangSmith** *(optional, currently OFF)* | Tracing & debugging | Fail-closed OFF; redacts emails, keys, signed URLs, prompts, and source chunks by default |

## 4. Retention & Deletion
- **Workspace / source deletion:** Permanently removes DB rows (cascading segments, claims, artifacts) and deletes stored objects from private R2 storage.
- **Deletion tombstones:** Retained for **30 days** (`DELETION_TOMBSTONE_RETENTION_DAYS`) solely to prevent deleted records from reappearing during backup restores.
- **Export links:** Expire automatically after **7 days** (`EXPORT_LINK_TTL_SECONDS`).
- **Security & audit logs:** Retained for **180 days** (`SECURITY_LOG_RETENTION_DAYS`) per operational security & CERT-In direction readiness.

## 5. Your Rights (DPDP Act 2023)
You may request:
1. **Access** to personal data and workspace records held about you.
2. **Correction & erasure** (including self-service source and workspace deletion).
3. **Withdrawal of consent** (note: withdrawing processing consent for core workspace data prevents continued service delivery).
4. **Grievance redressal** via `[GRIEVANCE OFFICER EMAIL PLACEHOLDER]`, with escalation rights to the Data Protection Board of India as notified under the Act.

## 6. Security Measures
- Strict workspace isolation (`FORCE ROW LEVEL SECURITY` + server-side RBAC on every route).
- Upload validation (MIME, magic bytes, macro blocking, zip-bomb limits, optional ClamAV scanning).
- Prompt-injection delimiters (`<untrusted_source_evidence>`) and server-issued Citation Resolver (`[S1]` tags only).
- Automatic log & trace redaction of API keys, Bearer tokens, signed URLs, and raw document content.
