# syntax=docker/dockerfile:1.9
#
# Multi-stage build para el FastMCP orchestrator.
# - Stage 1 (builder): instala deps con uv en una venv aislada.
# - Stage 2 (runtime): copia sólo la venv + código; imagen mínima python:3.12-slim.
#
# Variables de entorno en runtime (override desde Dokploy UI):
#   DJP_TRANSPORT       http (default) | stdio
#   DJP_HTTP_HOST       0.0.0.0 (default)
#   DJP_HTTP_PORT       8765 (default)
#   DJP_LOG_LEVEL       INFO (default)
#   DJP_REVIT_WS_URL    ws://<local-bridge>:17820  — opcional; sin esto las
#                       tools `revit_*` devuelven "not configured".
#   DJP_REVIT_WS_TOKEN  token plugin — opcional, mismo criterio.
#   FIRECRAWL_API_KEY   para RAG docs
#   ODOO_URL / ODOO_DB / ODOO_USER / ODOO_PASSWORD  para sync Odoo

FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

RUN pip install --no-cache-dir uv==0.4.30

WORKDIR /app

# Capa 1 — sólo lockfile + pyproject → cacheable cross-commits.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

# Capa 2 — código del proyecto.
COPY src/ ./src/
RUN uv sync --frozen --no-dev

# ────────────────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:${PATH}" \
    DJP_TRANSPORT=http \
    DJP_HTTP_HOST=0.0.0.0 \
    DJP_HTTP_PORT=8765 \
    DJP_LOG_LEVEL=INFO

# libglib necesario por matplotlib/cairo en algunas plataformas.
RUN apt-get update && apt-get install -y --no-install-recommends \
      libglib2.0-0 \
      libexpat1 \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -r djp && useradd -r -g djp -d /app djp

WORKDIR /app
COPY --from=builder --chown=djp:djp /app /app

USER djp
EXPOSE 8765

# Healthcheck simple: puerto TCP escuchando.
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import socket,sys; s=socket.socket(); s.settimeout(3); s.connect(('127.0.0.1', int('${DJP_HTTP_PORT:-8765}'))); s.close()" || exit 1

CMD ["python", "-m", "djp_mcp.server"]
