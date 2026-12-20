-- KIVO local PostgreSQL role bootstrap (runs once on fresh Docker volume)
-- Separates migration/owner role (kivo) from runtime app role (kivo_app)
-- per KIVO Security Standard KSS-010 and ADR-0007.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'kivo_app') THEN
    CREATE ROLE kivo_app
      WITH LOGIN
      PASSWORD 'kivo_app_local_password'
      NOSUPERUSER
      NOCREATEDB
      NOCREATEROLE
      NOINHERIT
      NOBYPASSRLS;
  END IF;
END
$$;

GRANT CONNECT ON DATABASE kivo TO kivo_app;
GRANT USAGE ON SCHEMA public TO kivo_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO kivo_app;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO kivo_app;
