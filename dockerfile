FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

# Unprivileged user. 1000:1000 matches the host user, so files created
# through the dev bind mount are not owned by root.
RUN groupadd --gid 1000 app \
    && useradd --uid 1000 --gid 1000 --create-home app

WORKDIR /app
RUN chown app:app /app
USER app

COPY --chown=app:app pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

COPY --chown=app:app . .

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && exec fastapi run app/main.py --host 0.0.0.0 --port 8000"]