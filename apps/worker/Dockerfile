# Build from repository root so both `kivo-api` and `kivo-worker` install cleanly.
# Render settings:
#   Service Type:    Background Worker
#   Root Directory:  (leave empty / repo root)
#   Dockerfile Path: apps/worker/Dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System libs required by RapidOCR / OpenCV on python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 libgl1 \
    && rm -rf /var/lib/apt/lists/*

# Create non-root runtime user with minimal privileges
RUN groupadd --system kivo && useradd --system --gid kivo kivo

# Copy and install shared API core (models, DB, R2 storage, validators, RapidOCR parsers)
COPY apps/api/pyproject.toml ./apps/api/pyproject.toml
COPY apps/api/src ./apps/api/src
RUN pip install --upgrade pip && pip install ./apps/api

# Copy and install Celery worker (depends on kivo-api already installed above)
COPY apps/worker/pyproject.toml ./apps/worker/pyproject.toml
COPY apps/worker/src ./apps/worker/src
RUN pip install --no-deps ./apps/worker

USER kivo

CMD ["celery", "-A", "kivo_worker.celery_app:celery_app", "worker", "--loglevel=INFO", "--concurrency=1"]
