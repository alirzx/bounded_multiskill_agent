# Optional packaging; host CLI does not need Docker.
FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1
WORKDIR /app
COPY pyproject.toml uv.lock ./
COPY src/ src/
ARG INSTALL_API=false
RUN if [ "$INSTALL_API" = "true" ]; then \
      uv sync --locked --no-dev --no-editable --extra api; \
    else uv sync --locked --no-dev --no-editable; fi

FROM python:3.12-slim
RUN useradd --create-home --uid 10001 agent
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER 10001
ENTRYPOINT ["multi-skill"]
CMD ["--help"]
