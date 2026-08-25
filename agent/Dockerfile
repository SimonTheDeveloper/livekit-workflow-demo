FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    build-essential \
    libffi-dev \
    libssl-dev \
 && rm -rf /var/lib/apt/lists/*

# shared/ is a sibling package imported as `shared.*` by agent code, so both
# it and agent/ get copied to the same /app root and PYTHONPATH=/app picks
# both up as top-level packages.
COPY agent/pyproject.toml ./agent/pyproject.toml
RUN pip install poetry && poetry config virtualenvs.create false

COPY shared ./shared
COPY agent ./agent

RUN cd agent && poetry install --only main --no-root

ENV PYTHONPATH=/app

CMD ["python", "-m", "agent.main", "start"]
