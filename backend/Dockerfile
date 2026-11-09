FROM python:3.13 as python-base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=off \
    PYSETUP_PATH="/opt/pysetup" \
    VENV_PATH="/opt/pysetup/.venv" \
    PATH="/opt/pysetup/.venv/bin:$PATH" \
    PYTHONPATH="/opt/cpat" \
    FORCE_HTTPS=false \
    OTEL_SDK_DISABLED=true

# Copia el binario oficial de UV (ultrarrápido y ligero)
COPY --from=ghcr.io/astral-sh/uv:0.6.3 /uv /bin/uv

WORKDIR $PYSETUP_PATH

# uv sync instala exactamente el lockfile en $VENV_PATH sin las dependencias de dev
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-editable

COPY backend/docker-entrypoint.sh /docker-entrypoint.sh
COPY backend/gunicorn_conf.py /gunicorn_conf.py
COPY backend /opt/cpat/backend

RUN chmod +x /docker-entrypoint.sh \
    && groupadd -g 10001 appgroup \
    && useradd -u 10001 -g 10001 -M -s /usr/sbin/nologin appuser \
    && chown -R appuser:appgroup /opt/pysetup /opt/cpat /docker-entrypoint.sh /gunicorn_conf.py

WORKDIR /opt/cpat
USER 10001
EXPOSE 8000
ENTRYPOINT ["sh", "/docker-entrypoint.sh"]
CMD ["gunicorn", "--config", "/gunicorn_conf.py", "backend.wsgi:application"]
