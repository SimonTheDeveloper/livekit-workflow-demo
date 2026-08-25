FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    build-essential \
    libffi-dev \
    libssl-dev \
 && rm -rf /var/lib/apt/lists/*

# shared/ is a sibling package imported as `shared.*` by backend code, so both
# it and backend/ get copied to the same /app root; the app is then run as
# `backend.main:app` (not `main:app`) so that import resolves.
COPY backend/pyproject.toml ./backend/pyproject.toml
RUN pip install poetry && poetry config virtualenvs.create false

COPY shared ./shared
COPY backend ./backend

RUN cd backend && poetry install --only main --no-root

ENV PYTHONPATH=/app

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8001"]
