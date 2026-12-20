# KIVO — DPDP Act 2023 & CERT-In Readiness Matrix (DRAFT)

> **Not formal legal advice.** Use this matrix during licensed Indian counsel review before opening KIVO to real public users.

Last updated: 2026-12-20

| Control Area | Requirement | Engineering Status in KIVO | Remaining Action Before Public Launch |
|---|---|---|---|
| **Tenant / Data Isolation** | Prevent unauthorized cross-user disclosure | **IMPLEMENTED & LIVE VERIFIED** — runtime `DATABASE_URL` uses dedicated **`kivo_app`** (`NOBYPASSRLS`, `NOSUPERUSER`) with `FORCE RLS` on 32 tables (`SAME_USER=1, OTHER_USER=0, EMPTY_CONTEXT=0`) | Copy `kivo_app` `DATABASE_URL` to cloud host env vars |
| **Security & Incident Logging (CERT-In)** | Retain redacted system/security logs for 180 days | **IMPLEMENTED** — `audit_events` + `SECURITY_LOG_RETENTION_DAYS=180` + structured log redaction | Define incident response & 6-hour CERT-In reporting playbook owner |
| **NTP Time Synchronization** | Synchronized UTC timestamps | **IMPLEMENTED** — UTC `timezone=True` timestamps throughout API/DB | Confirm cloud hosting provider uses NTP-synced clocks |
| **Private File Storage** | Prevent public exposure of user documents | **CODE IMPLEMENTED** — opaque keys + 5-min signed URLs | **Disable public `r2.dev` access** on Cloudflare R2 bucket `kivo` |
| **Malware Defense** | Scan untrusted uploaded files | **IMPLEMENTED** — native TCP ClamAV `zINSTREAM` scanner (`malware.py`) + Docker `--profile security` | Enable `CLAMAV_ENABLED=true` & `CLAMAV_FAIL_CLOSED=true` in production |
| **Upload Rights Notice** | Confirm lawful basis before ingestion | **IMPLEMENTED** — `rights_confirmation=true` enforced server-side | Review wording with counsel |
| **Erasure & Retention** | Delete sources/workspaces + tombstone replay | **IMPLEMENTED** — cascading DB + R2 deletes + 30-day `deletion_tombstones` | Add automated scheduled tombstone/export purge job in prod |
| **Sub-processor Disclosure & DPA** | Disclose external processors (Neon, R2, Upstash, Groq, OpenRouter) | **DRAFTED** in `PRIVACY_POLICY_DRAFT.md` | Counsel sign-off + verify DPA / zero-training terms for each provider |
| **Grievance Officer & Entity Details** | Publish legal entity, address & Grievance Officer email | **PLACEHOLDERS READY** | Fill real legal entity name & Grievance Officer contact |
| **Age Gating / Verifiable Parental Consent** | DPDP Act protections for children (<18) | `is_adult_confirmed` column exists in DB | Implement onboarding age gate if serving users under 18 |
| **LangSmith / Observability Privacy** | Prevent PII/document leaks to third-party tracers | **IMPLEMENTED** — fail-closed OFF + regex/block redaction (`observability.py`) | Keep `LANGSMITH_REDACT_CONTENT=true` in all environments |
