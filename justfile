# Recetas del día a día. `just` sin argumentos lista todas.
# docker compose ya lee el .env de la raíz: just no lo carga.

set dotenv-load := false

compose := "docker compose"
compose_pg := "docker compose --profile local-postgres -f docker-compose.yml -f docker-compose.postgres.yml"
migrations := "/opt/cpat/backend/modules/migracion/migrations"

[private]
default:
    @just --list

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
logs service="cpat-api":
    {{ compose }} logs -f {{ service }}

# Estado de los contenedores
[group('docker')]
ps:
    {{ compose }} ps

# Abre una shell en el contenedor del API
[group('docker')]
shell:
    {{ compose }} exec cpat-api bash

# Instala dependencias y activa los hooks de pre-commit
[group('calidad')]
setup:
    poetry install
    poetry run pre-commit install
    yarn install --frozen-lockfile

# Corre los tests (acepta argumentos de pytest)
[group('calidad')]
test *args:
    poetry run pytest {{ args }}

# Ruff lint, con la misma versión que el hook
[group('calidad')]
lint:
    poetry run pre-commit run ruff-check --all-files

# Ruff format, con la misma versión que el hook
[group('calidad')]
fmt:
    poetry run pre-commit run ruff-format --all-files

# Todos los hooks de pre-commit sobre el repo
[group('calidad')]
check:
    poetry run pre-commit run --all-files

# Vulnerabilidades conocidas en las dependencias
[group('calidad')]
audit:
    poetry run pip-audit

# Aplica las migraciones (apply.py, igual que en cert); requiere el API arriba
[group('migraciones')]
migrate:
    {{ compose }} exec -w {{ migrations }} cpat-api python apply.py

# Crea una revisión de Alembic vacía
[group('migraciones')]
migration message:
    {{ compose }} exec -w {{ migrations }} cpat-api alembic revision -m "{{ message }}"

# Revisión de Alembic aplicada en la base
[group('migraciones')]
db-current:
    {{ compose }} exec -w {{ migrations }} cpat-api alembic current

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
