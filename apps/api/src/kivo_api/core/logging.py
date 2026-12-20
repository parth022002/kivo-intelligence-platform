import contextvars
import logging
import re
from typing import Any

import structlog

correlation_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "correlation_id", default=""
)

# Fields that must NEVER appear in application logs (KSS-024 / SEC-T11)
SENSITIVE_KEYS = frozenset(
    {
        "authorization",
        "cookie",
        "set-cookie",
        "password",
        "secret",
        "token",
        "api_key",
        "apikey",
        "openai_api_key",
        "gemini_api_key",
        "anthropic_api_key",
        "clerk_secret_key",
        "signed_url",
        "upload_url",
        "download_url",
        "presigned_url",
        "raw_prompt",
        "prompt_text",
        "document_text",
        "answer_content",
        "content_text",
        "x-amz-signature",
        "x-amz-credential",
    }
)

_URL_SECRET_RE = re.compile(
    r"(X-Amz-Signature|X-Amz-Credential|X-Amz-Security-Token|token|key)=[^&\s]+",
    re.IGNORECASE,
)
_BEARER_RE = re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)


def redact_value(value: Any) -> Any:
    if isinstance(value, str):
        sanitized = _URL_SECRET_RE.sub(r"\1=[REDACTED]", value)
        sanitized = _BEARER_RE.sub("Bearer [REDACTED]", sanitized)
        return sanitized
    if isinstance(value, dict):
        return {
            k: "[REDACTED]" if str(k).lower() in SENSITIVE_KEYS else redact_value(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact_value(v) for v in value]
    return value


def _redaction_processor(
    _logger: Any, _method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    cid = correlation_id_var.get()
    if cid and "correlation_id" not in event_dict:
        event_dict["correlation_id"] = cid
    return redact_value(event_dict)


def configure_logging(log_level: str = "INFO") -> None:
    level = getattr(logging, log_level.upper(), logging.INFO)
    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _redaction_processor,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(level),
        cache_logger_on_first_use=True,
    )
    logging.basicConfig(level=level, format="%(message)s")


logger = structlog.get_logger("kivo_api")
