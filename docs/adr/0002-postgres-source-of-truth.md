# ADR 0002: PostgreSQL as the System of Record

- Status: Accepted
- Decision: Use PostgreSQL for transactional data and pgvector for semantic retrieval.
- Consequences: Keep canonical records in PostgreSQL; treat caches and derived indexes as rebuildable where practical; validate embedding dimensions before indexing.
