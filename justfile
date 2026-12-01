# Recetas del día a día. `just` sin argumentos lista todas.
# docker compose ya lee el .env de la raíz: just no lo carga.

set dotenv-load := false

compose := "docker compose"
compose_pg := "docker compose --profile local-postgres -f docker-compose.yml -f docker-compose.postgres.yml"
migrations := "/opt/cpat/backend/modules/migracion/migrations"

[private]
default:
    @just --list

# Levanta todo: API, Redis, workers y el front (Ctrl+C detiene el front; `just down` el resto)
[group('docker')]
dev: up-workers wait-api
    @[ -d frontend/node_modules ] || just front-install
    just front-dev

# Espera a que el API responda en /health (máx. 60 s)
[private]
wait-api timeout="60":
    #!/usr/bin/env bash
    set -euo pipefail
    for _ in $(seq {{ timeout }}); do
      curl -fsS localhost:8000/health >/dev/null 2>&1 && { echo "API lista en http://localhost:8000"; exit 0; }
      sleep 1
    done
    echo "El API no respondió en {{ timeout }} s; revisa: just logs" >&2
    exit 1

# Levanta API y Redis
[group('docker')]
up:
    {{ compose }} up --build -d

# Levanta API, Redis y los workers
[group('docker')]
up-workers:
    {{ compose }} --profile workers up --build -d

# Levanta API y Redis contra el Postgres local (host 5433)
[group('docker')]
up-postgres:
    {{ compose_pg }} up --build -d

# Baja todos los servicios (los volúmenes se mantienen)
[group('docker')]
down:
    {{ compose }} --profile workers --profile local-postgres down

# Sigue los logs de un servicio
[group('docker')]
logs service="cpat-backend":
    {{ compose }} logs -f {{ service }}

# Estado de los contenedores
[group('docker')]
ps:
    {{ compose }} ps

# Abre una shell en el contenedor del API
[group('docker')]
shell:
    {{ compose }} exec cpat-backend bash

# Instala dependencias y activa los hooks de pre-commit
[group('calidad')]
setup:
    yarn install --frozen-lockfile
    (cd backend && uv sync)
    (cd backend && uv run pre-commit install)
    (cd frontend && yarn install --frozen-lockfile)

# Corre los tests (acepta argumentos de pytest)
[group('calidad')]
[working-directory('backend')]
test *args:
    uv run pytest {{ args }}

# Dependencias del backend para el CI compartido (devsecopsWorkflows/Test).
# El runner no tiene pg_config: psycopg2 no se compila y se usa psycopg2-binary (grupo dev).
# --frozen usa uv.lock tal cual: en el PR de release-please, el pyproject sube de
# versión y sin --frozen uv vuelve a resolver, para lo que compila psycopg2 y falla.
[group('calidad')]
[working-directory('backend')]
install-dev:
    uv sync --frozen --no-install-package psycopg2

# Tests con cobertura; el CI compartido corre esta receta. --no-sync: no reinstala psycopg2
[group('calidad')]
[working-directory('backend')]
test-coverage:
    uv run --no-sync pytest --cov=. --cov-report=term-missing --cov-report=xml

# Ruff lint, con la misma versión que el hook
[group('calidad')]
lint:
    (cd backend && uv run pre-commit run ruff-check --all-files)

# Ruff format, con la misma versión que el hook
[group('calidad')]
fmt:
    (cd backend && uv run pre-commit run ruff-format --all-files)

# Todos los hooks de pre-commit sobre el repo
[group('calidad')]
check:
    (./backend/.venv/bin/pre-commit run --all-files)

# Vulnerabilidades conocidas en las dependencias
[group('calidad')]
[working-directory('backend')]
audit:
    uv run pip-audit

# Aplica las migraciones (apply.py, igual que en cert); requiere el API arriba
[group('migraciones')]
migrate:
    {{ compose }} exec -w {{ migrations }} cpat-backend python apply.py

# Crea una revisión de Alembic vacía
[group('migraciones')]
migration message:
    {{ compose }} exec -w {{ migrations }} cpat-backend alembic revision -m "{{ message }}"

# Revisión de Alembic aplicada en la base
[group('migraciones')]
db-current:
    {{ compose }} exec -w {{ migrations }} cpat-backend alembic current

# Levanta la API pública en http://localhost:8001 (docs en /docs)
[group('public-api')]
public-api-up:
    {{ compose }} --profile public-api up --build -d cpat-public-api

# Tests de la API pública (acepta argumentos de pytest)
[group('public-api')]
[working-directory('public-api')]
public-api-test *args:
    uv run pytest {{ args }}

# Regenera public-api/openapi/openapi.json (con --check solo verifica que esté al día)
[group('public-api')]
[working-directory('public-api')]
public-api-openapi *args:
    uv run python scripts/export_openapi.py {{ args }}

# Instala las dependencias del front
[group('frontend')]
[working-directory('frontend')]
front-install:
    yarn install --frozen-lockfile

# Front en modo desarrollo
[group('frontend')]
[working-directory('frontend')]
front-dev:
    yarn dev

# Build de producción del front
[group('frontend')]
[working-directory('frontend')]
front-build:
    yarn build

# Formatea el código del front con Prettier
[group('frontend')]
[working-directory('frontend')]
front-fmt:
    yarn format

# Verifica el formato del front con Prettier
[group('frontend')]
[working-directory('frontend')]
front-check:
    yarn format:check
