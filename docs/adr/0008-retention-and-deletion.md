# ADR-0008: Retention, Deletion Lineage & Redacted Logging (ADR-008, ADR-S07, ADR-S09)

- **Date:** 2026-12-20
- **Status:** Accepted default (subject to Indian counsel review before G4 pilot)

## Decision
- Original uploads retained while source is active; user can initiate source, workspace, or account deletion at any time.
- Deletion traverses lineage: original object in private storage → `source_versions` → `source_segments` & vectors → `claim_evidence` / derived caches → `exports` → `deletion_tombstones` (30-day retention for backup-restore replay).
- Export signed download links expire in **5 minutes** (GET URL); export artifact objects expire after **7 days**.
- Security audit logs retain metadata only (never raw documents, prompts, answers, secrets, or signed URLs) for a rolling **180-day** design target.
- Default AI provider policy requires **zero training on private user content** (OpenAI paid API default per ADR-001).
