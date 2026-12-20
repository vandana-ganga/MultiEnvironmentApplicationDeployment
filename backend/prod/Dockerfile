# ---------------------------------------------------------------
# Backend - PRODUCTION image
# Gunicorn WSGI server (no debug, no reloader), runs as a non-root user.
# ---------------------------------------------------------------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=3002 \
    GUNICORN_WORKERS=2

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

# Run as an unprivileged user
RUN useradd --create-home --uid 10001 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 3002

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
  CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://localhost:{os.getenv(\"PORT\",\"3002\")}/health', timeout=4)" || exit 1

# Shell form so $PORT / $GUNICORN_WORKERS are expanded; exec keeps gunicorn as PID 1
CMD exec gunicorn --bind 0.0.0.0:${PORT} --workers ${GUNICORN_WORKERS} \
    --access-logfile - --error-logfile - --log-level info app:app
