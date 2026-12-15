FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 WEB_CONCURRENCY=2
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# .dockerignore keeps .env, data/ and tests out of the image.
COPY . .
# /app/data holds users.csv, the audit log, images, documents and the Drive token:
# it is a volume so it survives rebuilds (and is backed up).
RUN useradd --create-home app && mkdir -p /app/data && chown -R app /app
USER app

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"
# Applies pending migrations and the (idempotent) catalogue seed, then serves.
# Fine for a single server; with several replicas run migrations as a one-off step instead.
# --proxy-headers: the real client address comes from Caddy (the only thing that can reach this port).
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed.run && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers ${WEB_CONCURRENCY} --proxy-headers --forwarded-allow-ips='*'"]
