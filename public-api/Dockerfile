# API pública CPAT. Imagen de producción; en local, compose monta src/ encima para --reload.
FROM ghcr.io/astral-sh/uv:0.13.9 AS uv

FROM python:3.13.18-slim-bookworm AS build
COPY --from=uv /uv /bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never
WORKDIR /app
# Primero solo las dependencias: esta capa se reutiliza mientras no cambie uv.lock.
COPY pyproject.toml uv.lock README.md LICENSE NOTICE ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable

FROM python:3.13.18-slim-bookworm
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
COPY --from=build /opt/venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
USER 10001
EXPOSE 8000
# uvicorn lee FORWARDED_ALLOW_IPS y WEB_CONCURRENCY del entorno.
# --timeout-keep-alive 65: mayor que el idle timeout del ALB (60 s). Con el de uvicorn (5 s), el pod cerraba
#   conexiones que el ALB seguía reutilizando y salían 502 esporádicos: quien cierra la conexión inactiva es el ALB.
# --timeout-graceful-shutdown 25: al recibir SIGTERM, espera hasta 25 s a que terminen las solicitudes en curso
#   (el tope por petición es 20 s), antes de los 30 s que Kubernetes da por defecto para el apagado.
CMD ["uvicorn","public_api.main:create_app","--factory","--host","0.0.0.0","--port","8000","--proxy-headers","--no-server-header","--no-access-log","--timeout-keep-alive","65","--timeout-graceful-shutdown","25"]
