FROM python:3.13-slim-bookworm AS checked
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
COPY requirements.txt requirements-dev.txt ./
RUN python -m pip install --no-cache-dir -r requirements-dev.txt
COPY pyproject.toml alembic.ini ./
COPY app ./app
COPY tools ./tools
COPY tests ./tests
COPY migrations ./migrations
RUN python -m ruff check app tools tests migrations && python -m mypy app && python -m pytest

FROM python:3.13-slim-bookworm AS runtime
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=checked /app/requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && useradd --uid 10001 --create-home agentai
COPY --from=checked --chown=10001:10001 /app/app ./app
COPY --from=checked --chown=10001:10001 /app/tools ./tools
COPY --from=checked --chown=10001:10001 /app/migrations ./migrations
COPY --from=checked --chown=10001:10001 /app/alembic.ini ./
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "tools.start_api"]
