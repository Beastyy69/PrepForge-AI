# Build from the repository root (needs both backend/ and ai-service/):
#   docker build -f backend/Dockerfile .
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# AI/ML package first: requirements.txt installs it from ../ai-service
COPY ai-service /ai-service
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/alembic.ini .
COPY backend/alembic ./alembic
COPY backend/app ./app

# Run as an unprivileged user
RUN useradd --create-home appuser && mkdir -p /app/storage && chown -R appuser /app/storage
USER appuser

EXPOSE 8000
# Apply migrations, then serve. PORT is set by hosts like Render; 8000 locally.
CMD ["sh", "-c", "alembic upgrade head && python -m app.cli sync-coding-bank && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
