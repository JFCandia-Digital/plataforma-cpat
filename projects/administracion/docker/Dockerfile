# Dockerfile
# Uses multi-stage builds requiring Docker 17.05 or higher
# See https://docs.docker.com/develop/develop-images/multistage-build/

# Creating a python base with shared environment variables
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


# Install poetry separated from system interpreter
RUN python3 -m venv $POETRY_VENV \
    && $POETRY_VENV/bin/pip install -U pip setuptools \
    && $POETRY_VENV/bin/pip install poetry==${POETRY_VERSION}

ENV PATH="${PATH}:${POETRY_VENV}/bin"

COPY libs /libs
# We copy our Python requirements here to cache them
# and install only runtime deps using poetry
WORKDIR $PYSETUP_PATH
<<<<<<<< HEAD:projects/administracion/docker/Dockerfile
COPY projects/administracion/poetry.lock ./
COPY projects/administracion/pyproject.toml ./
RUN poetry install --no-root

ENV FLASK_DEBUG=true

# Copying in our entrypoint
COPY projects/administracion/docker/docker-entrypoint.sh /docker/docker-entrypoint.sh

WORKDIR /home/src/administracion
COPY projects/administracion/administracion ./administracion
========
COPY projects/migracion/poetry.lock ./ 
COPY projects/migracion/pyproject.toml ./
RUN poetry install --no-root

ENV FLASK_DEBUG=true

# Copying in our entrypoint
COPY projects/migracion/docker/docker-entrypoint.dev.sh /docker/docker-entrypoint.sh

WORKDIR /home/src/migracion
COPY projects/migracion/migracion ./migracion
>>>>>>>> cpatmh-limpia:projects/migracion/docker/Dockerfile

EXPOSE 8001
ENTRYPOINT ["sh", "/docker/docker-entrypoint.sh"]

<<<<<<<< HEAD:projects/administracion/docker/Dockerfile
CMD cd ./administracion && python -m debugpy --listen 0.0.0.0:5679  -m flask run -h 0.0.0.0 -p 8001
========
CMD cd ./migracion && python -m debugpy --listen 0.0.0.0:5685  -m flask run -h 0.0.0.0 -p 8008
>>>>>>>> cpatmh-limpia:projects/migracion/docker/Dockerfile

# 'lint' stage runs black and isort
# running in check mode means build will fail if any linting errors occur
# FROM development AS lint
# RUN black --config ./pyproject.toml --check app tests
# RUN isort --settings-path ./pyproject.toml --recursive --check-only
# CMD ["tail", "-f", "/dev/null"]


# 'test' stage runs our unit tests with pytest and
# coverage.  Build will fail if test coverage is under 95%
# FROM development AS test
# RUN coverage run --rcfile ./pyproject.toml -m pytest ./tests
# RUN coverage report --fail-under 95
