# Backend image. Build from the repository root:
#   docker build -f packages/backend/Dockerfile -t agentshield-api .
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    AGENTSHIELD_DATA_DIR=/data

COPY pyproject.toml uv.lock ./
COPY packages/engine ./packages/engine
COPY packages/backend ./packages/backend
COPY examples ./examples

RUN uv sync --frozen --no-dev --package agentshield-backend

RUN useradd --create-home shield \
    && mkdir -p /data \
    && chown -R shield:shield /data /app
USER shield

EXPOSE 8000
CMD ["uv", "run", "--package", "agentshield-backend", "uvicorn", "agentshield_backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
