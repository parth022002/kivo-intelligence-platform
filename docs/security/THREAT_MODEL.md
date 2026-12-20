# KIVO — Threat Model & Implemented Mitigations (Release 1)

| Threat ID | Threat | Mitigation Implemented | Test Proof |
|---|---|---|---|
| THR-01 | Cross-tenant IDOR | Server-side `require_workspace_permission` + 404 anti-enumeration + PostgreSQL `FORCE RLS` | `test_auth_and_isolation.py` |
| THR-02 | Pooled RLS context leakage | `set_config('app.user_id', :uid, true)` (`SET LOCAL`) + non-owner `kivo_app` (`NOBYPASSRLS`) | `0002_rls_and_fts.py` |
| THR-03 | Malicious upload / macros / zip bomb | Extension + MIME + magic bytes + OOXML check + `vbaProject.bin` block + 10× ratio cap + opaque keys | `test_upload_security.py` |
| THR-04 | Signed URL theft / leakage | Short 5-min TTL + single object/method + log redaction regex strips `X-Amz-Signature` | `test_learn_heuristics_and_flow.py` |
| THR-05 | Indirect prompt injection | `<untrusted_source_evidence>` boundary + tag escaping + system policy outside data | `test_learn_heuristics_and_flow.py` |
| THR-06 | Fabricated AI citations | Server-issued `[S1]` slots resolved via `resolve_citations`; invalid tags stripped | `test_learn_heuristics_and_flow.py` |
| THR-08 | Tampered queue payload | HMAC-SHA256 signed envelopes + worker reloads authoritative DB perms | `test_learn_heuristics_and_flow.py` |
| THR-10/16 | Secrets or raw content in logs | `structlog` redaction processor strips keys, Bearer tokens, URLs, and raw text | `test_learn_heuristics_and_flow.py` |
| THR-11 | Forged/expired/wrong-origin JWT | Fail-closed RS256 JWKS check verifying `iss`, `exp`, `sub`, `alg=RS256`, `azp` | `test_auth_and_isolation.py` |
| THR-14/20 | Deletion residue / backup resurrection | Lineage report + `deletion_tombstones` (30-day replay) | `sources.py`, `users.py` |

## Open Items Before Pilot Gate G4
- Run live PostgreSQL RLS integration tests against Docker/Neon `kivo_app` role (Docker daemon was stopped during build).
- Add ClamAV malware scanning container in staging/production ingestion path.
- Complete Indian counsel review for DPDP Act 2023 & CERT-In 180-day log scope.
- Configure external rate limiting (Redis / WAF) & Sentry redaction before public exposure.
