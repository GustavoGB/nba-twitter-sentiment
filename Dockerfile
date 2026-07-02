FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Use the base image's Python rather than a uv-managed download
ENV UV_PYTHON_DOWNLOADS=0

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable

RUN useradd --create-home appuser \
    && mkdir -p /app/data /app/results \
    && chown -R appuser:appuser /app
USER appuser

ENV PATH="/app/.venv/bin:$PATH" \
    NEO4J_URI=bolt://neo4j:7687 \
    NEO4J_USER=neo4j

ENTRYPOINT ["nba-sentiment"]
CMD ["--help"]
