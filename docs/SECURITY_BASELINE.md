# Security Baseline — Required Before Production

- Verify Clerk JWT signature, issuer, audience, expiry, and authorized-party claims server-side.
- Resolve internal user identity from verified claims; never trust browser-supplied user IDs.
- Enforce workspace membership and role checks for every resource operation.
- Add PostgreSQL row-level security and test cross-tenant access denial.
- Keep buckets private; use short-lived, scoped signed URLs.
- Validate MIME type, extension, size, and content; scan uploads before parsing.
- Apply rate limits, quotas, abuse controls, and request size limits.
- Store secrets only in server-side secret management.
- Redact credentials and private content from logs.
- Maintain audit events for sensitive access, uploads, exports, and permission changes.
- Define retention, deletion, backup, restore, and incident-response procedures.
- Review AI provider retention/training settings and data processing terms.
- Require citations and evidence boundaries for knowledge-grounded answers.

Protected API routes intentionally fail closed until Clerk verification is implemented.
