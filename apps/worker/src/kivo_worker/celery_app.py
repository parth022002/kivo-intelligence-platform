"""Celery configuration compatible with both local Redis and Upstash TLS (`rediss://`)."""

from __future__ import annotations

import os
import ssl

from celery import Celery


def _strip_db_index_for_upstash(url: str) -> str:
    """Upstash Redis supports only DB 0; coerce trailing /1 or /2 to /0 for upstash.io."""
    if "upstash.io" in url and url.rsplit("/", 1)[-1].isdigit():
        return f"{url.rsplit('/', 1)[0]}/0"
    return url


default_redis = os.getenv("REDIS_URL", "redis://localhost:6379/0")
broker = _strip_db_index_for_upstash(os.getenv("CELERY_BROKER_URL") or default_redis)
backend = _strip_db_index_for_upstash(os.getenv("CELERY_RESULT_BACKEND") or default_redis)

# Celery 5.x prioritizes os.environ["CELERY_BROKER_URL"] over conf.update()
os.environ["CELERY_BROKER_URL"] = broker
os.environ["CELERY_RESULT_BACKEND"] = backend

celery_app = Celery("kivo", broker=broker, backend=backend, include=["kivo_worker.tasks"])

conf_updates: dict[str, object] = {
    "broker_url": broker,
    "result_backend": backend,
    "task_serializer": "json",
    "accept_content": ["json"],
    "result_serializer": "json",
    "timezone": "UTC",
    "enable_utc": True,
    "task_track_started": True,
    "task_acks_late": True,
    "worker_prefetch_multiplier": 1,
    "broker_connection_retry_on_startup": True,
    "broker_transport_options": {"visibility_timeout": 3600},
    "result_expires": 3600,
}

# Upstash TLS (`rediss://`) requires explicit ssl_cert_reqs in Celery 5.x
if broker.startswith("rediss://"):
    conf_updates["broker_use_ssl"] = {"ssl_cert_reqs": ssl.CERT_REQUIRED}
if backend.startswith("rediss://"):
    conf_updates["redis_backend_use_ssl"] = {"ssl_cert_reqs": ssl.CERT_REQUIRED}

celery_app.conf.update(**conf_updates)
