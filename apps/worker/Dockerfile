FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Create non-root runtime user with minimal privileges
RUN groupadd --system kivo && useradd --system --gid kivo kivo

COPY pyproject.toml ./
COPY src ./src

RUN pip install --upgrade pip && pip install .

USER kivo

CMD ["celery", "-A", "kivo_worker.celery_app:celery_app", "worker", "--loglevel=INFO", "--concurrency=2"]
