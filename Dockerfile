FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN groupadd --gid 10001 appuser \
    && useradd --uid 10001 \
        --gid 10001 \
        --create-home appuser

COPY --chown=appuser:appuser . .

RUN pip install ".[dev]" \
    && chown appuser:appuser /app

USER appuser