FROM python:3.12-slim

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /backend/

# Сначала только зависимости: слой кэшируется, пока не меняется pyproject.toml
COPY pyproject.toml ./
RUN pip install ".[dev]"

# Затем код: образ самодостаточен и без volume из docker-compose
COPY . .

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
