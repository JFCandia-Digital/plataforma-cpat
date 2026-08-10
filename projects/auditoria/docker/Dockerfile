# Dockerfile

FROM python:3.10 as python-base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=off \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    PIP_DEFAULT_TIMEOUT=100 \
    POETRY_VIRTUALENVS_IN_PROJECT=true \
    POETRY_NO_INTERACTION=1 \
    PYSETUP_PATH="/opt/pysetup" \
    VENV_PATH="/opt/pysetup/.venv" \
    POETRY_VERSION=1.3.2 \
    POETRY_HOME="/opt/poetry" \
    POETRY_VENV="/opt/poetry-venv" \
    POETRY_CACHE_DIR="/opt/.cache"

RUN python3 -m venv $POETRY_VENV \
    && $POETRY_VENV/bin/pip install -U pip setuptools \
    && $POETRY_VENV/bin/pip install poetry==${POETRY_VERSION}

ENV PATH="${PATH}:${POETRY_VENV}/bin"

COPY libs /libs
WORKDIR $PYSETUP_PATH
COPY projects/auditoria/poetry.lock ./
COPY projects/auditoria/pyproject.toml ./
RUN poetry install --no-root

ENV FLASK_DEBUG=true

COPY projects/auditoria/docker/docker-entrypoint.sh /docker/docker-entrypoint.sh

ENV DIR="/service"

WORKDIR /home/src/auditoria
COPY projects/auditoria/auditoria ./auditoria

EXPOSE 8010
ENTRYPOINT ["sh", "/docker/docker-entrypoint.sh"]

CMD cd ./auditoria && python -m debugpy --listen 0.0.0.0:5687  -m flask run -h 0.0.0.0 -p 8010











