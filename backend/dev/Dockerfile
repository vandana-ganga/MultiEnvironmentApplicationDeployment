# ---------------------------------------------------------------
# Backend - DEVELOPMENT image
# Flask built-in server with debug + auto-reload, for fast iteration.
# Source code is bind-mounted by docker-compose, so edits on the host
# are picked up without rebuilding the image.
# ---------------------------------------------------------------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=3001

WORKDIR /app

# Install dependencies first so this layer is cached between code changes
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

EXPOSE 3001

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=5 \
  CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://localhost:{os.getenv(\"PORT\",\"3001\")}/health', timeout=4)" || exit 1

# app.py reads PORT and FLASK_DEBUG from the environment
CMD ["python", "app.py"]
