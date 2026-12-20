from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application
    app_name: str = "KIVO API"
    app_env: str = "local"
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"
    app_base_url: str = "http://localhost:3000"
    api_base_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:3000"

    # Authentication mode:
    # - "poc"   : no login required; auto-provisions one persistent POC user in DB (POC default)
    # - "clerk" : fail-closed Clerk RS256 JWKS verification (opt-in for multi-user production)
    auth_mode: str = "poc"
    poc_user_external_id: str = "poc-local-owner"
    poc_user_email: str = "poc@kivo.local"
    poc_user_display_name: str = "KIVO POC User"

    # Authentication (optional Clerk OIDC — only used when AUTH_MODE=clerk)
    clerk_secret_key: str | None = None
    clerk_jwks_url: str | None = None
    clerk_issuer: str | None = None
    clerk_jwt_audience: str | None = None
    clerk_authorized_parties: str = "http://localhost:3000"
    clerk_webhook_secret: str | None = None

    # Database
    database_url: str = "postgresql+asyncpg://kivo_app:kivo_app_local_password@localhost:5432/kivo"
    database_migration_url: str = (
        "postgresql+asyncpg://kivo:kivo_local_password@localhost:5432/kivo"
    )
    database_url_unpooled: str | None = None

    # Redis & Celery (local Redis or Upstash TLS `rediss://` + REST)
    redis_url: str = "redis://localhost:6379/0"
    upstash_redis_rest_url: str | None = None
    upstash_redis_rest_token: str | None = None
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    job_signing_secret: str = "local-dev-only-change-before-production-32bytes"

    # Private Object Storage (MinIO / R2 / S3)
    storage_provider: str = "s3"
    storage_endpoint_url: str | None = "http://localhost:9000"
    storage_region: str = "us-east-1"
    storage_bucket: str = "kivo-local"
    storage_access_key_id: str | None = "kivo_local"
    storage_secret_access_key: str | None = "kivo_local_secret"
    storage_force_path_style: bool = True
    signed_upload_ttl_seconds: int = 300
    signed_download_ttl_seconds: int = 300

    # Upload & Processing Limits (ADR-0006 / ADR-007 & ADR-009)
    max_upload_bytes: int = 26_214_400  # 25 MB
    max_document_pages: int = 150
    max_presentation_slides: int = 100
    max_files_per_workspace: int = 50
    max_concurrent_jobs_per_workspace: int = 3
    max_archive_uncompressed_bytes: int = 104_857_600  # 100 MB
    max_archive_expansion_ratio: int = 10
    ocr_enabled: bool = True

    # Malware Scanning (open-source ClamAV clamd TCP INSTREAM)
    clamav_enabled: bool = False
    clamav_host: str = "localhost"
    clamav_port: int = 3310
    clamav_timeout_seconds: int = 10
    clamav_fail_closed: bool = False

    # AI Gateway (Free-tier / Provider-Neutral: Groq primary, OpenRouter fallback)
    ai_provider_default: str = "groq"
    ai_model_default: str = "openai/gpt-oss-120b"
    ai_model_fast: str = "openai/gpt-oss-20b"
    ai_provider_fallback: str | None = "openrouter"
    ai_model_fallback: str | None = "openai/gpt-4o-mini"
    ai_monthly_workspace_budget_usd: float = 10.0
    ai_request_timeout_seconds: int = 45
    groq_api_key: str | None = None
    openrouter_api_key: str | None = None

    # Embeddings (lexical retrieval active by default; no paid embedding key required)
    embedding_provider: str = "none"
    embedding_model: str = "none"
    embedding_dimension: int = 1536

    # Observability (LangSmith redacted & fail-closed OFF by default)
    langsmith_tracing: bool = False
    langsmith_endpoint: str = "https://api.smith.langchain.com"
    langsmith_api_key: str | None = None
    langsmith_project: str = "kivo-dev"
    langsmith_redact_content: bool = True
    sentry_dsn: str | None = None
    sentry_environment: str = "local"

    # Retention (ADR-0008)
    export_link_ttl_seconds: int = 604_800  # 7 days
    deletion_tombstone_retention_days: int = 30
    security_log_retention_days: int = 180

    # Rate Limiting
    rate_limit_default_per_min: int = 120
    rate_limit_ai_per_min: int = 20
    rate_limit_upload_per_min: int = 15

    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env", ".env.local", "../../.env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def allowed_origins(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

    @property
    def authorized_parties_list(self) -> list[str]:
        return [x.strip() for x in self.clerk_authorized_parties.split(",") if x.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in {"prod", "production"}


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
