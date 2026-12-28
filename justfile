# Recetas del día a día. `just` sin argumentos lista todas.
# docker compose ya lee el .env de la raíz: just no lo carga.

set dotenv-load := false

compose := "docker compose"
compose_pg := "docker compose --profile local-postgres -f docker-compose.yml -f docker-compose.postgres.yml"
migrations := "/opt/cpat/backend/modules/migracion/migrations"

[private]
default:
    @just --list

# Levanta todo: API, Redis, workers, API pública y el front (Ctrl+C detiene el front; `just down` el resto)
[group('docker')]
dev: up-all (wait-http "localhost:8000/health" "API" "cpat-backend") (wait-http "localhost:8001/health" "API pública" "cpat-public-api")
    @[ -d frontend/node_modules ] || just front-install
    just front-dev

# Espera a que `url` responda (máx. `timeout` s); si no, sugiere ver los logs de `service`
[private]
wait-http url name service timeout="60":
    #!/usr/bin/env bash
    set -euo pipefail
    for _ in $(seq {{ timeout }}); do
      curl -fsS {{ url }} >/dev/null 2>&1 && { echo "{{ name }} lista en http://{{ url }}"; exit 0; }
      sleep 1
    done
    echo "{{ name }} no respondió en {{ timeout }} s; revisa: just logs {{ service }}" >&2
    exit 1

# Levanta API y Redis
[group('docker')]
up:
    {{ compose }} up --build -d

# Levanta API, Redis y los workers
[group('docker')]
up-workers:
    {{ compose }} --profile workers up --build -d

# Levanta API, Redis, workers y la API pública
[group('docker')]
up-all:
    {{ compose }} --profile workers --profile public-api up --build -d

# Levanta API y Redis contra el Postgres local (host 5433)
[group('docker')]
up-postgres:
    {{ compose_pg }} up --build -d

# Baja todos los servicios (los volúmenes se mantienen)
[group('docker')]
down:
    {{ compose }} --profile workers --profile local-postgres --profile public-api down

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

# El runner no tiene pg_config: psycopg2 no se compila y se usa psycopg2-binary (grupo dev).
# --frozen usa uv.lock tal cual: en el PR de release-please, el pyproject sube de
# versión y sin --frozen uv vuelve a resolver, para lo que compila psycopg2 y falla.
# Dependencias del backend y de la API pública para el CI compartido (devsecopsWorkflows/Test)
[group('calidad')]
install-dev:
    cd backend && uv sync --frozen --no-install-package psycopg2
    cd public-api && uv sync --frozen

# --no-sync: no reinstala psycopg2. La API pública corre unitarios y contrato (sin integración ni deriva).
# Tests con cobertura del backend y de la API pública; el CI compartido corre esta receta
[group('calidad')]
test-coverage:
    cd backend && uv run --no-sync pytest --cov=. --cov-report=term-missing --cov-report=xml
    cd public-api && uv run --no-sync pytest --cov=public_api --cov-report=term-missing --cov-report=xml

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

# Healthcheck QA contra staging (`qa.config.json`)
[group('calidad')]
qa-health:
    npx --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts

# Healthcheck QA contra el ambiente local del desarrollador
[group('calidad')]
qa-health-local:
    npx --yes tsx .claude/skills/qa-institucional/scripts/healthcheck.ts qa.config.local.json

# Typecheck + suite Playwright de staging (compuerta de PR)
[group('calidad')]
qa:
    npm --prefix qa run typecheck
    npm --prefix qa test
    npm --prefix qa run report:dev
    npm --prefix qa run report:html

# Typecheck + suite Playwright local (shift-left). Requiere QA_TEST_RUT en el entorno.
[group('calidad')]
qa-local:
    npm --prefix qa run typecheck
    npm --prefix qa run test:local
    npm --prefix qa run report:dev
    npm --prefix qa run report:html

# Vulnerabilidades conocidas en las dependencias
[group('calidad')]
[working-directory('backend')]
audit:
    uv run pip-audit

# Aplica las migraciones (apply.py, igual que en cert); requiere el API arriba
[group('migraciones')]
migrate:
    {{ compose }} exec -w {{ migrations }} cpat-backend python apply.py

# Revierte migraciones de Alembic (por defecto baja 1 revisión)
[group('migraciones')]
downgrade revision="-1":
    {{ compose }} exec -w {{ migrations }} cpat-backend alembic downgrade {{ revision }}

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

# Tests de integración contra un Postgres desechable (se levanta y se baja solo)
[group('public-api')]
public-api-test-integration *args:
    {{ compose }} --profile public-api-test up -d --wait cpat-public-api-test-db
    cd public-api && TEST_DB_HOST=127.0.0.1 TEST_DB_PORT=5434 TEST_DB_USER=postgres TEST_DB_PASS=postgres \
        TEST_DB_NAME=cpat_public_api_test uv run pytest -m integration {{ args }}; \
        status=$?; cd .. && {{ compose }} --profile public-api-test down cpat-public-api-test-db; exit $status

# Deriva: compara lo que la API espera con la base local real (solo lectura, con el rol de la API)
[group('public-api')]
[working-directory('public-api')]
public-api-drift *args:
    uv run pytest -m db_real {{ args }}

# Lint de la spec con Spectral (OWASP + reglas propias); falla también con warnings
[group('public-api')]
[working-directory('public-api')]
public-api-spectral:
    npx --yes @stoplight/spectral-cli@6.17.1 lint openapi/openapi.json --ruleset .spectral.yaml --fail-severity=warn

# Audita el uv.lock exportado: el paquete propio no está en PyPI y --strict fallaría con él
# Vulnerabilidades conocidas en las dependencias de la API pública
[group('public-api')]
[working-directory('public-api')]
public-api-audit:
    uv export --frozen --no-emit-project --all-groups --quiet | uv run pip-audit --strict --disable-pip -r /dev/stdin

# Tipos de la API pública con mypy (strict)
[group('public-api')]
[working-directory('public-api')]
public-api-typecheck:
    uv run mypy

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
