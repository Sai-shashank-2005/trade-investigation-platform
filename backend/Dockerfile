FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN groupadd --system appuser && useradd --system --gid appuser appuser \
    && mkdir -p /data /app/artifacts && chown -R appuser:appuser /data /app

COPY pyproject.toml ./
RUN pip install --no-cache-dir .

COPY . .
RUN chown -R appuser:appuser /app /data

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "set -e; if [ -f alembic.ini ]; then alembic upgrade head; fi; exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
