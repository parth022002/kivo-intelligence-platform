# API Conventions

- Versioned endpoints use `/api/v1`.
- Use JSON and Pydantic schemas.
- Use UUIDs for internal resource identifiers.
- Use cursor pagination for large collections.
- Return consistent error envelopes and request IDs as the API matures.
- Derive identity from verified Clerk claims.
- Resolve workspace access server-side for every workspace-scoped operation.
- Do not expose storage object keys or internal provider metadata.
- Use idempotency keys for upload initiation and retryable mutations.
