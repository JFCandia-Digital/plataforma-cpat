FROM python:3.13 as python-base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_NO_INTERACTION=1 \
    PYSETUP_PATH="/opt/pysetup" \
    VENV_PATH="/opt/pysetup/.venv" \
    POETRY_VERSION=1.8.5 \
    POETRY_VENV="/opt/poetry-venv" \
    PYTHONPATH="/opt/cpat" \
    FORCE_HTTPS=false

RUN python3 -m venv $POETRY_VENV \
    && $POETRY_VENV/bin/pip install -U pip setuptools \
    && $POETRY_VENV/bin/pip install poetry==${POETRY_VERSION}

ENV PATH="${PATH}:${POETRY_VENV}/bin"

WORKDIR $PYSETUP_PATH
COPY pyproject.toml ./
# Solo dependencias de terceros: backend/shared llega con COPY backend (PYTHONPATH=/opt/cpat).
RUN poetry install --no-root --no-ansi

# OpenTelemetry (trazas OTLP → Alloy → Tempo). Logs: stdout → Alloy → Loki.
# El bootstrap instala lo que detecta (Flask, requests, SQLAlchemy, Redis, boto).
# En el notebook OTEL_SDK_DISABLED=true; cert lo prende en Helm.
# pip del venv al día: la versión que trae la imagen base suele tener CVEs (pip-audit los reporta)
RUN . /opt/pysetup/.venv/bin/activate \
    && pip install --no-cache-dir -U pip \
    && pip install --no-cache-dir \
         opentelemetry-distro \
         opentelemetry-exporter-otlp-proto-http \
    && opentelemetry-bootstrap -a install \
    && pip install --no-cache-dir 'wrapt>=1.10,<2'
ENV OTEL_SDK_DISABLED=true

COPY docker/backend/docker-entrypoint.sh /docker-entrypoint.sh
COPY docker/backend/gunicorn_conf.py /gunicorn_conf.py
COPY backend /opt/cpat/backend
RUN chmod +x /docker-entrypoint.sh

WORKDIR /opt/cpat
EXPOSE 8000
ENTRYPOINT ["sh", "/docker-entrypoint.sh"]
CMD gunicorn --config /gunicorn_conf.py backend.wsgi:application
